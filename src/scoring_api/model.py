"""The model at run time: a versioned JSON file and a dot product. No pickle, no scikit-learn."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

MODEL_FILE = Path(__file__).with_name("model.json")


class InvalidInput(ValueError):
    """The caller sent something the model cannot score."""


@dataclass(frozen=True)
class Feature:
    name: str
    mean: float
    scale: float
    weight: float
    minimum: float
    maximum: float


@dataclass(frozen=True)
class Model:
    version: str
    intercept: float
    features: tuple[Feature, ...]

    @classmethod
    def load(cls, path: Path = MODEL_FILE) -> Model:
        raw = json.loads(path.read_text(encoding="utf-8"))
        features = tuple(Feature(**item) for item in raw["features"])
        return cls(raw["version"], raw["intercept"], features)

    def validate(self, payload: object) -> dict[str, float]:
        """Named features only: a list in the wrong order would score without any error."""
        if not isinstance(payload, dict):
            raise InvalidInput("'features' must be an object")
        expected = {f.name for f in self.features}
        if set(payload) != expected:
            missing, extra = sorted(expected - set(payload)), sorted(set(payload) - expected)
            raise InvalidInput(f"missing features {missing}, unknown features {extra}")
        for feature in self.features:
            value = payload[feature.name]
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise InvalidInput(f"'{feature.name}' must be a number")
            if not feature.minimum <= value <= feature.maximum:  # also rejects NaN
                raise InvalidInput(
                    f"'{feature.name}' must be between {feature.minimum:g} and {feature.maximum:g}"
                )
        return {f.name: float(payload[f.name]) for f in self.features}

    def score(self, values: dict[str, float]) -> float:
        total = self.intercept + sum(
            f.weight * (values[f.name] - f.mean) / f.scale for f in self.features
        )
        return 1 / (1 + math.exp(-total))
