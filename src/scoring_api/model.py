"""The model at run time: a JSON file and one weighted sum.

What it does: checks the inputs, computes the probability of late payment and names the reasons.
Who calls it: service.py for each new score; training/demo.py to measure the model.
What it returns: a probability between 0 and 1, and the names of the factors that raised it.

    model.json -> Model.load()
    inputs -> validate() -> score()   -> 0.27
                         -> reasons() -> ("late_payments_12m", "debt_ratio")
"""

# The model file is plain JSON, which can be read in a review and cannot run code.
import json

# exp turns the weighted sum into a probability.
import math

# Mapping accepts any dictionary-like input without allowing changes to it.
from collections.abc import Mapping

# Frozen records keep the weights from changing while the service runs.
from dataclasses import dataclass

# Path finds the file next to this module, wherever the package is installed.
from pathlib import Path

# Bad inputs are reported with the named error of this project.
from .errors import InvalidInput

# The model travels inside the package, so code and weights are always released together.
MODEL_FILE = Path(__file__).with_name("model.json")


# frozen=True: a weight that changes at run time would make scores impossible to explain.
@dataclass(frozen=True)
class Feature:
    """One input of the model: how to scale it, weigh it, check it and explain it."""

    # The name used in the request; order never matters.
    name: str
    # Average in the training data; subtracting it makes "average customer" equal zero.
    mean: float
    # Standard deviation (the usual distance from the average) in the training data.
    scale: float
    # Effect on risk of one standard deviation; positive raises the risk.
    weight: float
    # Smallest accepted value; below it the model has never seen data.
    minimum: float
    # Largest accepted value, for the same reason.
    maximum: float
    # Sentence shown when this input raises the risk.
    reason: str


# The whole model is one value that can be passed around and compared.
@dataclass(frozen=True)
class Model:
    """A logistic regression: a weighted sum turned into a probability."""

    # Stored with each score, so an old score can be explained with the right weights.
    version: str
    # The sum for a customer who is average in everything.
    intercept: float
    # Inputs in the order of the training data.
    features: tuple[Feature, ...]

    # A class method, because loading creates the object.
    @classmethod
    def load(cls, path: Path = MODEL_FILE) -> "Model":
        """Read a model file."""
        # UTF-8 is named because Windows would guess another encoding.
        raw = json.loads(path.read_text(encoding="utf-8"))
        # A missing or extra field in the file fails here, at start, not on a customer.
        features = tuple(Feature(**item) for item in raw["features"])
        # The metrics in the file are for people and are not needed to score.
        return cls(raw["version"], raw["intercept"], features)

    # Inputs come from outside, so nothing about them is trusted.
    def validate(self, inputs: object) -> dict[str, float]:
        """Return clean inputs, or raise InvalidInput with a message the caller can act on."""
        # A list in the wrong order would give a wrong score with no error, so only names are accepted.
        if not isinstance(inputs, Mapping):
            # The message says what to send.
            raise InvalidInput("'features' must be an object with named values")
        # The names that the model needs.
        expected = {feature.name for feature in self.features}
        # A missing name cannot be guessed; an extra one may be sensitive data sent by mistake.
        if set(inputs) != expected:
            # Sorted names make the message the same on every run.
            missing, extra = sorted(expected - set(inputs)), sorted(map(str, set(inputs) - expected))
            # Only names are repeated, never values, because messages end up in logs.
            raise InvalidInput(f"missing features {missing}, unknown features {extra[:5]}")
        # Then each value is checked on its own.
        return {feature.name: self._number(feature, inputs[feature.name]) for feature in self.features}

    # One value, one rule set; static because it needs no weights.
    @staticmethod
    def _number(feature: Feature, value: object) -> float:
        """Return one value as a float, or raise InvalidInput."""
        # Python counts True as the number 1, so booleans are refused first.
        if isinstance(value, bool) or not isinstance(value, int | float):
            # "0.3" as text is refused too: silent conversion hides client bugs.
            raise InvalidInput(f"'{feature.name}' must be a number")
        # NaN (not a number) fails every comparison, so this line refuses it as well.
        if not feature.minimum <= value <= feature.maximum:
            # The accepted range is public, so it can be part of the message.
            raise InvalidInput(f"'{feature.name}' must be between {feature.minimum:g} and {feature.maximum:g}")
        # Adding 0.0 turns -0.0 into 0.0, so equal inputs always have equal fingerprints.
        return float(value) + 0.0

    # The effect of each input is needed twice: for the score and for the reasons.
    def _effects(self, values: Mapping[str, float]) -> dict[str, float]:
        """Return how much each input moves the sum, compared with the average customer."""
        # Scale first, then weigh: this is what the training code did too.
        return {f.name: f.weight * (values[f.name] - f.mean) / f.scale for f in self.features}

    # The score is a probability, so it can be compared with a limit set by the business.
    def score(self, values: Mapping[str, float]) -> float:
        """Return the probability of late payment."""
        # The sum starts from the average customer.
        total = self.intercept + sum(self._effects(values).values())
        # The logistic function squeezes any number into the range from 0 to 1.
        return 1 / (1 + math.exp(-total))

    # A refused person has the right to a reason, and a linear model can give the true one.
    def reasons(self, values: Mapping[str, float]) -> tuple[str, ...]:
        """Name the inputs that raised the risk, strongest first, without any number."""
        # The size of an effect would reveal the input itself, so only names leave this method.
        raised = {name: effect for name, effect in self._effects(values).items() if effect > 0}
        # Equal effects are ordered by name, so the answer never depends on chance.
        return tuple(sorted(raised, key=lambda name: (-raised[name], name)))

    # The sentences live in the model file, next to the weights that they explain.
    def explain(self, names: tuple[str, ...]) -> list[dict[str, str]]:
        """Turn stored names into sentences for the response."""
        # A quick index by name.
        texts = {feature.name: feature.reason for feature in self.features}
        # A name from an older model may be gone, so the name itself is the fallback.
        return [{"feature": name, "reason": texts.get(name, name)} for name in names]
