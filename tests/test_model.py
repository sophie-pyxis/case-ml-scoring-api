"""Prove that the JSON model scores, checks and explains correctly.

What it does: compares the served model with scikit-learn and with simple truths about risk.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion stops the CI.

    training data -> scikit-learn --+
                  -> model.json ----+-> same probabilities
"""

# The committed model file is compared with a new export.
import json

# NumPy compares whole columns with a tolerance.
import numpy as np

# pytest checks expected errors and runs one test with many inputs.
import pytest

# Hypothesis invents inputs and looks for one that breaks the rule.
from hypothesis import given

# Strategies describe which inputs are possible.
from hypothesis import strategies as st

# A valid request.
from conftest import GOOD

# The error that clients see as a 400.
from scoring_api.errors import InvalidInput

# The model under test.
from scoring_api.model import Model

# The training code, for the comparison.
from train import INPUTS, TARGET, export, fit, split

# Loaded once, because it never changes.
MODEL = Model.load()
# Any valid request: each input within its limits.
VALID = st.fixed_dictionaries({f.name: st.floats(f.minimum, f.maximum) for f in MODEL.features})


# The export would be worthless if it scored differently.
def test_the_json_model_equals_scikit_learn() -> None:
    """The served model and the trained model agree on customers they have not seen."""
    # The same split as in training.
    x_train, x_test, y_train, _, _ = split()
    # Train the original once more.
    scaler, trained = fit(x_train, y_train)
    # Probabilities of the original.
    expected = trained.predict_proba(scaler.transform(x_test[:500]))[:, 1]
    # Probabilities of the JSON file.
    actual = [MODEL.score(dict(zip(INPUTS, row, strict=True))) for row in x_test[:500]]
    # Eight decimals, far more than the two that are served.
    np.testing.assert_allclose(actual, expected, atol=1e-8)


# A model file that nobody can rebuild cannot be reviewed.
def test_the_committed_model_can_be_rebuilt() -> None:
    """Training again gives the committed file."""
    # The file in the repository.
    committed = json.loads(TARGET.read_text(encoding="utf-8"))
    # A new training run.
    rebuilt = export()
    # Metrics are rounded, so they must be identical.
    assert rebuilt["metrics"] == committed["metrics"]
    # Weights may differ in the last bits between processors.
    assert rebuilt["intercept"] == pytest.approx(committed["intercept"], rel=1e-6)


# A probability outside 0..1 would break every limit set by the business.
@given(VALID)
def test_every_valid_request_gives_a_probability(inputs: dict[str, float]) -> None:
    """No valid input, however extreme, breaks the formula."""
    # Validate first, as the service does.
    values = MODEL.validate(inputs)
    # Both ends are possible only through rounding of very extreme inputs.
    assert 0 <= MODEL.score(values) <= 1


# If this fails, the training data or a sign is wrong.
@given(VALID, st.integers(0, 11))
def test_one_more_late_payment_never_lowers_the_risk(inputs: dict[str, float], late: int) -> None:
    """The model must agree with common sense on its strongest input."""
    # The same customer with fewer late payments.
    before = MODEL.score(MODEL.validate(inputs | {"late_payments_12m": late}))
    # And with one more.
    after = MODEL.score(MODEL.validate(inputs | {"late_payments_12m": late + 1}))
    # Equal is possible when the probability is already at the end of the scale.
    assert after >= before


# The first reason is the one a refused person will read.
def test_reasons_name_the_strongest_factor_first() -> None:
    """Six late payments matter more than a slightly low income."""
    # Only two inputs are worse than the average.
    values = GOOD | {"late_payments_12m": 6, "months_as_customer": 200, "income_monthly": 4000}
    # Names, strongest first.
    assert MODEL.reasons(MODEL.validate(values)) == ("late_payments_12m", "income_monthly")


# A name without a sentence would reach the customer as a technical word.
def test_every_input_has_a_sentence() -> None:
    """Reasons are written for people."""
    # Explain all inputs at once.
    explained = MODEL.explain(tuple(INPUTS))
    # A sentence has spaces, a technical name has not.
    assert all(" " in item["reason"] for item in explained)


# Each case is a mistake that a real client makes.
@pytest.mark.parametrize(
    # The name of the argument.
    "inputs",
    # One wrong request per line.
    [
        # Nothing was sent.
        None,
        # A list in the right order still hides which value is which.
        [5000, 0.3, 24, 1],
        # Text instead of a number.
        GOOD | {"debt_ratio": "0.3"},
        # True would count as 1.
        GOOD | {"late_payments_12m": True},
        # Below the smallest accepted value.
        GOOD | {"debt_ratio": -1},
        # Not a number at all.
        GOOD | {"debt_ratio": float("nan")},
        # Larger than any real value.
        GOOD | {"income_monthly": float("inf")},
        # A sensitive field that the model must never see.
        GOOD | {"gender": 1},
        # Three inputs are missing.
        {"debt_ratio": 0.3},
    ],
)
# One test runs for each case above.
def test_wrong_inputs_are_refused(inputs: object) -> None:
    """The model never guesses."""
    # The named error becomes a 400.
    with pytest.raises(InvalidInput):
        # Validation is the first step of every request.
        MODEL.validate(inputs)


# Two spellings of zero must not look like two different requests.
def test_minus_zero_and_zero_are_the_same_input() -> None:
    """Equal numbers have equal text, so a retry is recognised."""
    # repr shows the sign that == ignores.
    assert repr(MODEL.validate(GOOD | {"debt_ratio": -0.0})["debt_ratio"]) == "0.0"
