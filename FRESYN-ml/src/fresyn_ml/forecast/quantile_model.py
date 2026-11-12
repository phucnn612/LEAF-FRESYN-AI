"""Module B: LightGBM quantile regression on recovered demand (Mô-đun B, mục 5 và 6).

One model per quantile level, one model for all products of the store. Training
rows are (product, target day) pairs with a demand label and a target day on or
before ``train_end``; days module A could not recover have no label and are left
out. Predicted quantiles are sorted per row when models cross (the count is kept)
and negative values become 0.
"""

from __future__ import annotations

import json
import platform
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Sequence

import lightgbm as lgb
import numpy as np
import pandas as pd
import yaml

from fresyn_ml.data.working import DATA_CONFIG
from fresyn_ml.features import FeatureConfig, build_features, demand_labels, load_feature_config

KEYS = ["product_code", "date"]
METADATA = "metadata.json"


def _model_file(level: float) -> str:
    """One file per level, exact to the 6 decimals a level may have: ``q0.1.txt``."""
    return "q" + f"{level:.6f}".rstrip("0") + ".txt"


@dataclass(frozen=True)
class ModelConfig:
    method: str
    min_training_rows: int
    seed: int
    num_boost_round: int
    params: dict = field(default_factory=dict)


def load_model_config(path: Path = DATA_CONFIG.parent / "model.yaml") -> ModelConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))["model_b"]
    return ModelConfig(
        method=str(raw["method"]),
        min_training_rows=int(raw["min_training_rows"]),
        seed=int(raw["seed"]),
        num_boost_round=int(raw["num_boost_round"]),
        params=dict(raw["params"]),
    )


class ModelMismatch(ValueError):
    """A saved model does not match the feature table or grid it is used with."""


class LightGBMQuantile:
    """Primary forecaster for ``run_pipeline`` (the ``Forecaster`` protocol)."""

    def __init__(
        self,
        selling_hours: tuple[int, int],
        config: ModelConfig | None = None,
        features: FeatureConfig | None = None,
    ):
        self.config = config or load_model_config()
        self.features = features or load_feature_config()
        self.selling_hours = selling_hours
        self.method = self.config.method
        self.models: dict[float, lgb.Booster] = {}
        self.train_dates: tuple[pd.Timestamp, pd.Timestamp] | None = None
        self.stats: dict[str, object] = {}

    def describe(self) -> dict:
        """Settings for the run metadata."""
        return {"model": asdict(self.config), "features": asdict(self.features), "last_fit": self.stats}

    def forecast(
        self,
        recovered: pd.DataFrame,
        hourly: pd.DataFrame,
        train_end: pd.Timestamp,
        targets: Sequence[pd.Timestamp],
        levels: Sequence[float],
    ) -> dict[tuple[str, pd.Timestamp], list[float]]:
        """Train on target days up to ``train_end``, predict ``(product, target)`` quantiles.

        Returns ``{}`` (every product falls back) when the store has fewer than
        ``min_training_rows`` labelled training rows. Every target must be after
        ``train_end``, so a model never sees the day it forecasts.
        """
        train_end = pd.Timestamp(train_end)
        targets = [pd.Timestamp(t) for t in targets]
        if any(t <= train_end for t in targets):
            raise ValueError("every target must be after train_end")
        table = build_features(recovered, hourly, self.features, self.selling_hours)
        table = table.merge(demand_labels(recovered), on=KEYS, how="left")
        train = table[(table["date"] <= train_end) & table["label"].notna()]
        if len(train) < self.config.min_training_rows:
            self.models = {}
            self.train_dates = None
            self.stats = {"training_rows": len(train), "trained": False}
            return {}
        self.fit(train, levels)
        rows = table[table["date"].isin(targets)]
        predicted, crossings = self.predict(rows)
        self.stats = {
            "training_rows": len(train),
            "trained": True,
            "train_dates": [train["date"].min().date().isoformat(), train_end.date().isoformat()],
            "crossing_rows": crossings,
            "predicted_rows": len(rows),
        }
        return {(p, d): list(v) for p, d, v in zip(rows["product_code"], rows["date"], predicted)}

    def fit(self, train: pd.DataFrame, levels: Sequence[float]) -> None:
        columns = list(self.features.columns)
        self.models = {}
        self.train_dates = None
        for level in levels:
            params = {**self.config.params, "objective": "quantile", "alpha": float(level), "seed": self.config.seed}
            data = lgb.Dataset(train[columns], label=train["label"].to_numpy(dtype=float), free_raw_data=False)
            self.models[float(level)] = lgb.train(params, data, num_boost_round=self.config.num_boost_round)
        self.train_dates = (train["date"].min(), train["date"].max())

    def predict(self, rows: pd.DataFrame) -> tuple[np.ndarray, int]:
        """``len(rows) x levels`` quantiles, sorted per row and floored at 0, and the crossing count."""
        columns = list(self.features.columns)
        if rows.empty:
            return np.empty((0, len(self.models))), 0
        raw = np.column_stack([self.models[level].predict(rows[columns]) for level in sorted(self.models)])
        crossings = int((np.diff(raw, axis=1) < 0).any(axis=1).sum())
        return np.maximum(np.sort(raw, axis=1), 0.0), crossings

    def save(self, directory: Path, data_version: str, code_version: str | None = None) -> Path:
        """Write one model file per level and ``metadata.json`` into a new directory."""
        if not self.models or self.train_dates is None:
            raise ValueError("model must be trained before saving")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=False)  # never overwrite an earlier training
        for level, booster in self.models.items():
            booster.save_model(str(directory / _model_file(level)))
        metadata = {
            "data_version": data_version,
            "code_version": code_version,
            "config": asdict(self.config),
            "seed": self.config.seed,
            "libraries": {"lightgbm": lgb.__version__, "pandas": pd.__version__, "numpy": np.__version__,
                          "python": platform.python_version()},
            "feature_columns": list(self.features.columns),
            "feature_config": asdict(self.features),
            "selling_hours": list(self.selling_hours),
            "quantile_levels": sorted(self.models),
            "train_dates": [d.date().isoformat() for d in self.train_dates],
        }
        (directory / METADATA).write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return directory

    @classmethod
    def load(cls, directory: Path, selling_hours: tuple[int, int], features: FeatureConfig | None = None) -> "LightGBMQuantile":
        """Load a saved model only with matching features and verified selling hours."""
        directory = Path(directory)
        metadata = json.loads((directory / METADATA).read_text(encoding="utf-8"))
        if metadata.get("selling_hours") != list(selling_hours):
            raise ModelMismatch("saved selling hours differ from current or are missing")
        model = cls(selling_hours, config=ModelConfig(**metadata["config"]), features=features)
        if metadata["feature_columns"] != list(model.features.columns):
            raise ModelMismatch(
                f"saved features {metadata['feature_columns']} differ from current {list(model.features.columns)}"
            )
        saved = metadata["feature_config"]
        if saved["min_labels"] != model.features.min_labels:
            raise ModelMismatch(f"saved feature settings {saved} differ from current {asdict(model.features)}")
        model.models = {
            float(level): lgb.Booster(model_file=str(directory / _model_file(level)))
            for level in metadata["quantile_levels"]
        }
        model.train_dates = tuple(pd.Timestamp(d) for d in metadata["train_dates"])
        return model
