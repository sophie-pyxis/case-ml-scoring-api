"""Train on synthetic data and export the model as JSON. The export is refused if it is weak."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

TARGET = Path(__file__).parents[1] / "src" / "scoring_api" / "model.json"
LIMITS = {
    "income_monthly": (0, 1_000_000),
    "debt_ratio": (0, 5),
    "months_as_customer": (0, 1200),
    "late_payments_12m": (0, 12),
}
MINIMUM_AUC = 0.70


def synthetic_customers(rows: int = 20_000, seed: int = 7) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    income = rng.lognormal(8.3, 0.5, rows)
    debt = rng.beta(2, 4, rows)
    months = rng.integers(1, 180, rows)
    late = rng.binomial(12, 0.08, rows)
    logit = -2.6 + 2.4 * debt + 0.55 * late - 0.006 * months - 0.00004 * (income - 4000)
    return np.column_stack([income, debt, months, late]), rng.random(rows) < 1 / (
        1 + np.exp(-logit)
    )


def main() -> dict:
    x, y = synthetic_customers()
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=7, stratify=y
    )
    scaler = StandardScaler().fit(x_train)
    model = LogisticRegression().fit(scaler.transform(x_train), y_train)
    predicted = model.predict_proba(scaler.transform(x_test))[:, 1]
    metrics = {
        "auc": round(float(roc_auc_score(y_test, predicted)), 4),
        "brier": round(float(brier_score_loss(y_test, predicted)), 4),
        "base_rate": round(float(y_test.mean()), 4),
    }
    if metrics["auc"] < MINIMUM_AUC:
        raise SystemExit(f"model refused: {metrics}")
    features = [
        {
            "name": name,
            "mean": float(scaler.mean_[i]),
            "scale": float(scaler.scale_[i]),
            "weight": float(model.coef_[0][i]),
            "minimum": limits[0],
            "maximum": limits[1],
        }
        for i, (name, limits) in enumerate(LIMITS.items())
    ]
    export = {
        "version": "1.0.0",
        "intercept": float(model.intercept_[0]),
        "features": features,
        "metrics": metrics,
    }
    TARGET.write_text(json.dumps(export, indent=2) + "\n", encoding="utf-8")
    return metrics


if __name__ == "__main__":
    print(main())
