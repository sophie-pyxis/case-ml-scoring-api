import json
import sys
from pathlib import Path

import boto3
import numpy as np
import pytest
from moto import mock_aws

from scoring_api.api import RETENTION_SECONDS, ScoringApi
from scoring_api.model import Model
from scoring_api.store import DynamoStore

GOOD = {
    "income_monthly": 5000,
    "debt_ratio": 0.3,
    "months_as_customer": 24,
    "late_payments_12m": 1,
}


class Clock:
    now = 1_000_000

    def __call__(self):
        return self.now


@pytest.fixture
def api(monkeypatch):
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, "test")
    with mock_aws():
        table = boto3.resource("dynamodb", region_name="us-east-1").create_table(
            TableName="scores",
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
        )
        yield ScoringApi(Model.load(), DynamoStore(table), Clock())


def call(api, route, body=None, score_id=None, key=None):
    event = {
        "routeKey": route,
        "headers": {"idempotency-key": key} if key else {},
        "pathParameters": {"id": score_id},
        "body": body if isinstance(body, str) else json.dumps(body),
    }
    response = api.handle(event)
    return response["statusCode"], json.loads(response.get("body", "null"))


def test_create_read_and_delete(api):
    status, created = call(api, "POST /scores", {"features": GOOD})
    assert status == 201 and 0 < created["score"] < 1
    assert call(api, "GET /scores/{id}", score_id=created["id"]) == (200, created)
    assert call(api, "DELETE /scores/{id}", score_id=created["id"]) == (204, None)
    assert call(api, "GET /scores/{id}", score_id=created["id"])[0] == 404


def test_a_retry_returns_the_first_score(api):
    first = call(api, "POST /scores", {"features": GOOD}, key="order-1")
    assert call(api, "POST /scores", {"features": GOOD}, key="order-1") == first
    other = GOOD | {"debt_ratio": 0.9}
    assert call(api, "POST /scores", {"features": other}, key="order-1")[0] == 409


def test_expired_scores_are_hidden(api):
    _, created = call(api, "POST /scores", {"features": GOOD})
    api.clock.now += RETENTION_SECONDS
    assert call(api, "GET /scores/{id}", score_id=created["id"])[0] == 404
    api.clock.now -= RETENTION_SECONDS


@pytest.mark.parametrize(
    "body",
    [
        "not json",
        "[]",
        {},
        {"features": [1, 2, 3, 4]},
        {"features": GOOD | {"debt_ratio": "0.3"}},
        {"features": GOOD | {"debt_ratio": -1}},
        {"features": GOOD | {"debt_ratio": float("nan")}},
        {"features": GOOD | {"gender": 1}},
        {"features": {"debt_ratio": 0.3}},
    ],
)
def test_bad_input_is_a_400(api, body):
    assert call(api, "POST /scores", body)[0] == 400


def test_unknown_route_is_a_404(api):
    assert call(api, "PUT /scores")[0] == 404


def test_logs_hold_no_feature_values(api, caplog):
    caplog.set_level("INFO")
    call(api, "POST /scores", {"features": GOOD | {"income_monthly": 4321.5}})
    assert "4321" not in caplog.text and '"status": 201' in caplog.text


def test_json_model_equals_scikit_learn():
    """The exported file must score like the model that was trained."""
    sys.path.insert(0, str(Path(__file__).parents[1] / "training"))
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from train import LIMITS, synthetic_customers

    x, y = synthetic_customers()
    x_train, x_test, y_train, _ = train_test_split(x, y, test_size=0.25, random_state=7, stratify=y)
    scaler = StandardScaler().fit(x_train)
    trained = LogisticRegression().fit(scaler.transform(x_train), y_train)
    expected = trained.predict_proba(scaler.transform(x_test[:200]))[:, 1]
    model = Model.load()
    actual = [model.score(dict(zip(LIMITS, row, strict=True))) for row in x_test[:200]]
    np.testing.assert_allclose(actual, expected, atol=1e-6)
