"""Train the credit-risk model on made-up customers and write model.json.

What it does: invents customers, fits a logistic regression, measures it, exports it as JSON.
Who calls it: a person (`python training/train.py`), and demo.py and the tests for the data.
What it returns: the metrics; it stops with an error when the model is too weak.

    synthetic_customers -> split 75/25 -> scale -> fit -> measure -> good enough? -> model.json
                                                                       no -> stop, old file stays
"""

# The model file is plain JSON.
import json

# Path accepts Windows and Unix paths.
from pathlib import Path

# NumPy draws the random customers and does the arithmetic.
import numpy as np

# The type of every table and column in this file.
from numpy.typing import NDArray

# Logistic regression: a weighted sum turned into a probability.
from sklearn.linear_model import LogisticRegression

# AUC measures the order of the customers; Brier measures the probabilities themselves.
from sklearn.metrics import brier_score_loss, roc_auc_score

# Splits customers into a part for learning and a part for checking.
from sklearn.model_selection import train_test_split

# Brings all inputs to the same scale, so weights can be compared.
from sklearn.preprocessing import StandardScaler

# A table or a column of decimal numbers.
type Numbers = NDArray[np.float64]
# The file that the service loads.
TARGET = Path(__file__).resolve().parents[1] / "src" / "scoring_api" / "model.json"
# For each input: smallest value, largest value, and the sentence shown when it raises the risk.
INPUTS: dict[str, tuple[float, float, str]] = {
    # Income per month; the currency does not matter in made-up data.
    "income_monthly": (0, 1_000_000, "Lower monthly income than the average customer"),
    # Part of the income that already goes to debts; 0.3 means 30%.
    "debt_ratio": (0, 5, "Higher debt compared with income than the average customer"),
    # How long the person has been a customer.
    "months_as_customer": (0, 1200, "Shorter history as a customer than the average"),
    # Payments that came late in the last year; at most one per month.
    "late_payments_12m": (0, 12, "More late payments in the last 12 months than the average customer"),
}
# Below this value the model orders customers too badly to be useful.
MINIMUM_AUC = 0.70


# The formula is known, so the best possible result is known as well.
def synthetic_customers(rows: int = 20_000, seed: int = 7) -> tuple[Numbers, NDArray[np.bool_], Numbers]:
    """Invent customers; return inputs, late payers and the true probability of each one."""
    # A fixed seed gives the same customers on every computer.
    rng = np.random.default_rng(seed)
    # Incomes have a long tail to the right, which the log-normal shape imitates.
    income = rng.lognormal(8.3, 0.5, rows)
    # A share between 0 and 1, most often near one third.
    debt = rng.beta(2, 4, rows)
    # From one month to fifteen years.
    months = rng.integers(1, 180, rows)
    # Twelve months, each with an 8% chance of a late payment.
    late = rng.binomial(12, 0.08, rows)
    # The hidden rule that the model has to discover.
    logit = -2.6 + 2.4 * debt + 0.55 * late - 0.006 * months - 0.00004 * (income - 4000)
    # The logistic function turns the sum into a probability.
    truth = 1 / (1 + np.exp(-logit))
    # Chance decides who pays late, so even a perfect model makes mistakes.
    return np.column_stack([income, debt, months, late]), rng.random(rows) < truth, truth


# Training and measuring must never see the same customer.
def split() -> tuple[Numbers, Numbers, NDArray[np.bool_], NDArray[np.bool_], Numbers]:
    """Return inputs and outcomes for training and for checking, plus the true probabilities of the check part."""
    # The made-up population.
    inputs, late, truth = synthetic_customers()
    # stratify keeps the share of late payers equal in both parts.
    parts = train_test_split(inputs, late, truth, test_size=0.25, random_state=7, stratify=late)
    # The true probability of the training part is not used, so it is not returned.
    return parts[0], parts[1], parts[2], parts[3], parts[5]


# The scaler learns only from the training part, or the check part would leak into the model.
def fit(inputs: Numbers, late: NDArray[np.bool_]) -> tuple[StandardScaler, LogisticRegression]:
    """Learn the scale and the weights."""
    # Average and usual distance of each input.
    scaler = StandardScaler().fit(inputs)
    # The default penalty is weak with 15,000 customers and four inputs.
    return scaler, LogisticRegression().fit(scaler.transform(inputs), late)


# Ten digits are far more than needed, and they hide the last-bit noise of different processors.
def _tidy(value: float) -> float:
    """Round to ten significant digits, so every computer writes the same file."""
    # The format "g" counts significant digits, not decimals.
    return float(f"{value:.10g}")


# Kept apart from main, so a test can compare it with the committed file.
def export() -> dict[str, object]:
    """Train, measure and return the content of model.json."""
    # Two parts that share no customer.
    x_train, x_test, y_train, y_test, _ = split()
    # Learn from the first part.
    scaler, model = fit(x_train, y_train)
    # Predict the second part; column 1 is the probability of "late".
    predicted = model.predict_proba(scaler.transform(x_test))[:, 1]
    # Four decimals: more would only show the noise of this sample.
    metrics = {
        # 0.5 is a coin, 1.0 is perfect order.
        "auc": round(float(roc_auc_score(y_test, predicted)), 4),
        # Mean squared error of the probability; lower is better.
        "brier": round(float(brier_score_loss(y_test, predicted)), 4),
        # Share of late payers, needed to judge the Brier score.
        "base_rate": round(float(y_test.mean()), 4),
    }
    # A weak model must not replace a good one.
    if metrics["auc"] < MINIMUM_AUC:
        # SystemExit stops the script and leaves the old file untouched.
        raise SystemExit(f"model refused: {metrics}")
    # One entry per input, in the order of the columns.
    features = [
        # Everything the service needs to check, score and explain this input.
        {
            # Used by the client in the request.
            "name": name,
            # Learned from the training part.
            "mean": _tidy(scaler.mean_[index]),
            # Learned from the training part.
            "scale": _tidy(scaler.scale_[index]),
            # Effect of one unit of scale.
            "weight": _tidy(model.coef_[0][index]),
            # Outside the limits the service refuses to score.
            "minimum": low,
            # The other end of the range.
            "maximum": high,
            # Written by a person, because the model knows only numbers.
            "reason": reason,
        }
        # The table at the top is the single source of names and limits.
        for index, (name, (low, high, reason)) in enumerate(INPUTS.items())
    ]
    # The version changes when the weights change.
    return {"version": "1.0.0", "intercept": _tidy(model.intercept_[0]), "features": features, "metrics": metrics}


# Writes only after every check has passed.
def main() -> None:
    """Write the model file and show its metrics."""
    # Fails before writing when the model is weak.
    content = export()
    # Indented JSON shows each changed weight as one line in a review.
    TARGET.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8", newline="\n")
    # The same numbers as in the file.
    print(content["metrics"])


# Runs only as a script, never on import.
if __name__ == "__main__":
    # Hand over to the function above.
    main()
