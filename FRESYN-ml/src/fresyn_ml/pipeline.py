"""``run_pipeline``: the one call the backend makes after an upload (ML-07).

Output follows "Đầu ra ML để duyệt schema BE-04" in
docs/03-Ky-thuat/Data-Contract-Backend-ML.md: a status for every product, quantile
groups with one origin each, warning codes from one catalogue, and run metadata.
``validate_output`` checks that contract; ``run_pipeline`` calls it before returning,
so a wrong output raises instead of reaching the backend.

Example (the backend owns reading the file and publishing the run)::

    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    daily, hourly = to_working_tables(frame)
    result = run_pipeline(daily, hourly, progress=lambda step: print(step))
    result.products     # product_code, result_status, method, warnings
    result.quantiles    # product_code, kind, method, forecast_origin_date, target_date, quantile_level, value
    result.recovered    # Data Contract "Kết quả A"
    result.metadata     # dict, JSON-serialisable
"""

from __future__ import annotations

import platform
from dataclasses import asdict, dataclass, field
from importlib.metadata import version
from pathlib import Path
from typing import Callable, Protocol, Sequence

import numpy as np
import pandas as pd
import yaml

from fresyn_ml.data.working import DATA_CONFIG, load_selling_hours
from fresyn_ml.evaluation.backtest import (
    MISSING_POINT,
    NO_HISTORY,
    TOO_FEW_ERRORS,
    BaselineConfig,
    forecast_for_day,
    level_column,
    load_baseline_config,
    rolling_backtest,
)
from fresyn_ml.evaluation.compare import pinball_loss
from fresyn_ml.evaluation.metrics import IN_STOCK
from fresyn_ml.features import demand_labels
from fresyn_ml.forecast.quantile_model import LightGBMQuantile
from fresyn_ml.recovery import RecoveryConfig, load_recovery_config, recover_demand

METADATA_VERSION = "1"
FALLBACK = "fallback_baseline"
MOVING_AVERAGE = "moving_average_7"
AVAILABLE, FALLBACK_STATUS, UNAVAILABLE = "available", "fallback", "unavailable"
TOMORROW, BACKTEST = "tomorrow", "backtest"

SHORT_HISTORY = "short_history"
INSUFFICIENT = "insufficient_forecast_data"
WARNINGS = {
    SHORT_HISTORY,
    "missing_hourly_sales",
    "missing_stockout_signal",
    "shared_profile",
    "unrecoverable_day",
    INSUFFICIENT,
}
# Internal ML-04 reasons, reported to the backend in the shared catalogue.
REASON_TO_WARNING = {MISSING_POINT: SHORT_HISTORY, TOO_FEW_ERRORS: SHORT_HISTORY, NO_HISTORY: SHORT_HISTORY}

PRODUCT_COLUMNS = ["product_code", "result_status", "method", "warnings"]
QUANTILE_COLUMNS = ["product_code", "kind", "method", "forecast_origin_date", "target_date", "quantile_level", "value"]
DAY = pd.Timedelta(days=1)


@dataclass(frozen=True)
class PipelineConfig:
    quantile_levels: tuple[float, ...]
    fallback_window_days: int
    min_history_days: int
    backtest_days: int
    stale_history: str
    selling_hours: tuple[int, int]
    baseline: BaselineConfig
    recovery: RecoveryConfig


def load_pipeline_config(path: Path = DATA_CONFIG.parent / "model.yaml") -> PipelineConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))["pipeline"]
    baseline = load_baseline_config(path)
    config = PipelineConfig(
        quantile_levels=baseline.quantile_levels,
        fallback_window_days=int(raw["fallback_window_days"]),
        min_history_days=int(raw["min_history_days"]),
        backtest_days=int(raw["backtest_days"]),
        stale_history=str(raw["stale_history"]),
        selling_hours=load_selling_hours(),
        baseline=baseline,
        recovery=load_recovery_config(path),
    )
    if config.stale_history != UNAVAILABLE:
        raise ValueError("only stale_history: unavailable is implemented")
    if not 1 <= config.min_history_days <= config.fallback_window_days or config.backtest_days < 0:
        raise ValueError("need 1 <= min_history_days <= fallback_window_days and backtest_days >= 0")
    return config


class Forecaster(Protocol):
    """Primary method (module B). ``LightGBMQuantile`` is the implementation."""

    method: str

    def forecast(
        self,
        recovered: pd.DataFrame,
        hourly: pd.DataFrame,
        train_end: pd.Timestamp,
        targets: Sequence[pd.Timestamp],
        levels: Sequence[float],
    ) -> dict[tuple[str, pd.Timestamp], list[float]]:
        """Learn from target days up to ``train_end``; return quantiles per (product, target)."""
        ...

    def describe(self) -> dict:
        """Settings, plus ``last_fit`` statistics of the latest ``forecast`` call."""
        ...


DEFAULT_PRIMARY = "lightgbm"


@dataclass
class PipelineResult:
    products: pd.DataFrame
    quantiles: pd.DataFrame
    recovered: pd.DataFrame
    metadata: dict = field(default_factory=dict)


class PipelineOutputError(ValueError):
    """The output breaks the BE-04 contract; the run must be marked failed."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def fallback_forecast(labels: pd.DataFrame, origin: pd.Timestamp, config: PipelineConfig) -> dict[str, list[float]]:
    """Empirical quantiles of each product's labels in ``(origin - window, origin]``.

    Products with fewer than ``min_history_days`` labels in the window are left out.
    """
    window = labels[(labels["date"] <= origin) & (labels["date"] > origin - config.fallback_window_days * DAY)]
    result = {}
    for product, values in window.groupby("product_code")["label"]:
        if len(values) >= config.min_history_days:
            result[product] = [float(v) for v in np.quantile(values.to_numpy(), config.quantile_levels)]
    return result


def select_primary(quantiles: pd.DataFrame, outcomes: pd.DataFrame, candidates: Sequence[str], levels) -> dict:
    """Pick the candidate with the lowest pinball loss on the backtest days.

    Scores only in-stock product-days (observed sales are the true demand there) on
    which every candidate has quantiles. Keeps ``candidates[0]`` on a tie or with no
    such day. ``outcomes`` has ``product_code, target_date, actual, status``.
    """
    keys = ["product_code", "target_date"]
    backtest = quantiles[(quantiles["kind"] == BACKTEST) & quantiles["method"].isin(candidates)]
    wide = {
        method: group.pivot_table(index=keys, columns="quantile_level", values="value")[list(levels)]
        for method, group in backtest.groupby("method")
    }
    in_stock = outcomes[outcomes["status"] == IN_STOCK].set_index(keys)["actual"]
    pairs = in_stock.index
    for method in candidates:
        pairs = pairs.intersection(wide[method].index) if method in wide else pairs[:0]
    pairs = pairs.sort_values()
    losses = (
        {m: pinball_loss(in_stock.loc[pairs].to_numpy(), wide[m].loc[pairs].to_numpy(), levels) for m in candidates}
        if len(pairs) else None
    )
    chosen = min(candidates, key=lambda m: (losses[m], candidates.index(m))) if losses else candidates[0]
    return {"metric": "pinball_in_stock_backtest", "pairs": len(pairs), "losses": losses, "chosen": chosen}


def run_pipeline(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    config: PipelineConfig | None = None,
    primary: Forecaster | str | None = DEFAULT_PRIMARY,
    progress: Callable[[str], None] | None = None,
    select: bool = True,
) -> PipelineResult:
    """Recover demand (A), forecast the backtest days and tomorrow, validate, return.

    ``daily``/``hourly`` come from ``to_working_tables``. Tomorrow is ``date_max + 1``
    with origin ``date_max`` for every product. Backtest day T uses origin ``T - 1``
    and only data before T; the primary model for the backtest learns from target days
    before the first backtest day. ``primary`` defaults to LightGBM (module B); ``None``
    uses only ``fallback_baseline``. A product gets the primary method only if it also
    has ``min_history_days`` labels in the fallback window. With ``select``, tomorrow's
    method is whichever of the primary and ``moving_average_7`` scores better on the
    backtest days (``select_primary``); the choice is in ``metadata["methods"]``.
    Raises ``PipelineOutputError`` if the output breaks the contract.
    """
    config = config or load_pipeline_config()
    if primary == DEFAULT_PRIMARY:
        primary = LightGBMQuantile(config.selling_hours)
    report = progress or (lambda step: None)
    if daily.empty:
        raise ValueError("daily has no rows")
    origin = daily["date"].max()
    products = sorted(daily["product_code"].unique())

    report("recovery")
    recovered = recover_demand(daily, hourly, config.recovery, config.selling_hours)
    labels = demand_labels(recovered)

    report("backtest")
    rows, statuses, fits = [], [], {}
    backtest_warnings: dict[str, set[str]] = {}
    targets = [origin - k * DAY for k in range(config.backtest_days - 1, -1, -1)]
    if primary and targets:
        modelled = primary.forecast(recovered, hourly, targets[0] - DAY, targets, config.quantile_levels)
        fits["backtest"] = primary.describe()["last_fit"]
    for target in targets:
        present = set(daily.loc[daily["date"] == target, "product_code"])
        fallback_t = fallback_forecast(labels[labels["date"] < target], target - DAY, config)
        methods = [(FALLBACK, fallback_t)]
        if primary:
            methods.append((primary.method, {p: v for (p, d), v in modelled.items() if d == target and p in fallback_t}))
        for method, forecasts in methods:
            for product in sorted(present.intersection(forecasts)):
                rows += _rows(product, BACKTEST, method, target - DAY, target, config.quantile_levels, forecasts[product])
    columns = [level_column(level) for level in config.quantile_levels]
    selection = None
    if targets:
        average = rolling_backtest(daily, hourly, targets, config.baseline, config.selling_hours)
        for row in average.to_dict("records"):
            if isinstance(row["reason"], str):
                backtest_warnings.setdefault(row["product_code"], set()).add(REASON_TO_WARNING[row["reason"]])
                continue
            values = [row[column] for column in columns]
            rows += _rows(row["product_code"], BACKTEST, MOVING_AVERAGE, row["target_date"] - DAY, row["target_date"], config.quantile_levels, values)
        if primary and select:
            candidates = [primary.method, MOVING_AVERAGE]
            selection = select_primary(pd.DataFrame(rows, columns=QUANTILE_COLUMNS), average, candidates, config.quantile_levels)

    # Tomorrow last, so the primary keeps the model trained on all data (the one to save).
    report("forecast")
    on_origin = set(daily.loc[daily["date"] == origin, "product_code"])
    fallback = fallback_forecast(labels, origin, config)
    main, main_method = {}, primary.method if primary else None
    if selection and selection["chosen"] == MOVING_AVERAGE:
        main_method = MOVING_AVERAGE
        ahead = forecast_for_day(daily, hourly, origin + DAY, config.baseline, config.selling_hours)
        main = {row["product_code"]: [row[column] for column in columns]
                for row in ahead.to_dict("records") if not isinstance(row["reason"], str) and row["product_code"] in fallback}
    elif primary:
        modelled = primary.forecast(recovered, hourly, origin, [origin + DAY], config.quantile_levels)
        main = {p: v for (p, d), v in modelled.items() if p in fallback}
        fits["tomorrow"] = primary.describe()["last_fit"]
    for product in products:
        warnings = []
        if product not in on_origin:
            status, method, values = UNAVAILABLE, None, None
            warnings.append(INSUFFICIENT)
        elif product in main:
            status, method, values = AVAILABLE, main_method, main[product]
        elif product in fallback:
            status, method, values = FALLBACK_STATUS, FALLBACK, fallback[product]
            if primary:  # the primary method declined it: too little history for its features
                warnings.append(SHORT_HISTORY)
        else:
            status, method, values = UNAVAILABLE, None, None
            warnings += [SHORT_HISTORY, INSUFFICIENT]
        statuses.append((product, status, method, warnings))
        if values is not None:
            rows += _rows(product, TOMORROW, method, origin, origin + DAY, config.quantile_levels, values)

    report("validate")
    # Module A warnings of the days whose labels feed tomorrow's forecast window.
    recent = recovered[recovered["date"] > origin - config.fallback_window_days * DAY]
    a_warnings = recent.groupby("product_code")["warnings"].agg(lambda lists: {code for codes in lists for code in codes})
    product_table = pd.DataFrame(
        [
            {
                "product_code": product,
                "result_status": status,
                "method": method,
                "warnings": sorted(set(warnings) | a_warnings.get(product, set()) | backtest_warnings.get(product, set())),
            }
            for product, status, method, warnings in statuses
        ],
        columns=PRODUCT_COLUMNS,
    )
    result = PipelineResult(
        products=product_table,
        quantiles=pd.DataFrame(rows, columns=QUANTILE_COLUMNS),
        recovered=recovered,
        metadata=_metadata(config, origin, primary, fits, main_method, selection),
    )
    validate_output(result, daily, config)
    return result


def validate_output(result: PipelineResult, daily: pd.DataFrame, config: PipelineConfig) -> None:
    """Raise ``PipelineOutputError`` listing every way ``result`` breaks the BE-04 contract."""
    problems: list[str] = []
    origin = daily["date"].max()
    expected = set(daily["product_code"])
    grid = list(config.quantile_levels)
    products = result.products

    if products["product_code"].duplicated().any():
        problems.append("a product appears more than once in products")
    missing, extra = expected - set(products["product_code"]), set(products["product_code"]) - expected
    if missing:
        problems.append(f"products missing from output: {sorted(missing)}")
    if extra:
        problems.append(f"unknown products in output: {sorted(extra)}")
    for row in products.itertuples(index=False):
        codes = list(row.warnings) if isinstance(row.warnings, list) else None
        if codes is None or len(set(codes)) != len(codes) or not set(codes) <= WARNINGS:
            problems.append(f"{row.product_code}: warnings must be a list of unique catalogue codes")
            codes = []
        if row.result_status not in (AVAILABLE, FALLBACK_STATUS, UNAVAILABLE):
            problems.append(f"{row.product_code}: unknown result_status {row.result_status!r}")
        elif row.result_status == UNAVAILABLE and (not codes or not pd.isna(row.method)):
            problems.append(f"{row.product_code}: unavailable needs a warning and no method")
        elif row.result_status == FALLBACK_STATUS and row.method != FALLBACK:
            problems.append(f"{row.product_code}: fallback must use {FALLBACK}")
        elif row.result_status == AVAILABLE and (pd.isna(row.method) or row.method == FALLBACK):
            problems.append(f"{row.product_code}: available needs the primary method")

    quantiles = result.quantiles
    if quantiles[QUANTILE_COLUMNS].isna().any().any():
        problems.append("quantiles must not contain null keys or values")
    if not set(quantiles["product_code"]) <= expected:
        problems.append("quantiles contain products outside input")
    tomorrow = quantiles[quantiles["kind"] == TOMORROW]
    served = products[products["result_status"] != UNAVAILABLE].set_index("product_code")["method"]
    groups = tomorrow.groupby("product_code")["method"].agg(lambda m: set(m))
    for product, method in served.items():
        if groups.get(product) != {method}:
            problems.append(f"{product}: tomorrow quantiles must exist for exactly its method {method}")
    for product in set(groups.index) - set(served.index):
        problems.append(f"{product}: unavailable product has tomorrow quantiles")
    if not tomorrow.empty and (
        (tomorrow["forecast_origin_date"] != origin).any() or (tomorrow["target_date"] != origin + DAY).any()
    ):
        problems.append("tomorrow quantiles must have origin date_max and target date_max + 1")
    backtest = quantiles[quantiles["kind"] == BACKTEST]
    if ((backtest["target_date"] - backtest["forecast_origin_date"]) != DAY).any():
        problems.append("backtest quantiles must have origin target - 1 day")
    if not set(quantiles["kind"]) <= {TOMORROW, BACKTEST}:
        problems.append("quantile kind must be tomorrow or backtest")

    for key, group in quantiles.groupby(["product_code", "kind", "method", "target_date"]):
        values = group["value"].to_numpy(dtype=float)
        if group["forecast_origin_date"].nunique() != 1:
            problems.append(f"{key}: more than one origin")
        if list(group["quantile_level"]) != grid:
            problems.append(f"{key}: levels differ from the configured grid")
        if not np.isfinite(values).all() or (values < 0).any() or (np.diff(values) < 0).any():
            problems.append(f"{key}: values must be finite, >= 0 and non-decreasing")

    recovered = result.recovered
    if len(recovered) != len(daily) or recovered.duplicated(["product_code", "date"]).any():
        problems.append("recovered must have one row per daily row")
    if set(map(tuple, recovered[["product_code", "date"]].to_numpy())) != set(
        map(tuple, daily[["product_code", "date"]].to_numpy())
    ):
        problems.append("recovered keys must match input product-days")
    if not np.isfinite(recovered["observed_qty"].to_numpy(dtype=float)).all():
        problems.append("observed_qty must be finite")
    known = recovered["recovered_qty"].notna()
    if not np.isfinite(recovered.loc[known, "recovered_qty"].to_numpy(dtype=float)).all():
        problems.append("known recovered_qty must be finite")
    if (recovered.loc[known, "recovered_qty"].astype(float) < recovered.loc[known, "observed_qty"] - 1e-9).any():
        problems.append("recovered_qty below observed_qty")
    if problems:
        raise PipelineOutputError(problems)


def _rows(product, kind, method, origin, target, levels, values) -> list[dict]:
    return [
        {"product_code": product, "kind": kind, "method": method, "forecast_origin_date": origin,
         "target_date": target, "quantile_level": float(level), "value": float(value)}
        for level, value in zip(levels, values)
    ]


def _metadata(config: PipelineConfig, origin: pd.Timestamp, primary: Forecaster | None, fits: dict,
              main_method: str | None, selection: dict | None) -> dict:
    settings = asdict(config)
    settings["quantile_levels"] = list(config.quantile_levels)
    return {
        "metadata_version": METADATA_VERSION,
        "quantile_levels": list(config.quantile_levels),
        "config": settings,
        "seed": primary.describe()["model"]["seed"] if primary else None,  # A and baselines use none
        "model_b": {**primary.describe(), "last_fit": None, "fits": fits} if primary else None,
        "forecast_origin_date": origin.date().isoformat(),
        "target_date": (origin + DAY).date().isoformat(),
        "methods": {"primary": main_method, "fallback": FALLBACK, "backtest": [MOVING_AVERAGE], "selection": selection},
        "libraries": {
            "python": platform.python_version(),
            "fresyn_ml": version("fresyn-ml"),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "lightgbm": version("lightgbm"),
        },
    }
