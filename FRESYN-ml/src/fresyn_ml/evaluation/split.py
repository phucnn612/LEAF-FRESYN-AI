"""Chronological train / evaluation split."""

from __future__ import annotations

import pandas as pd

TRAIN_DAYS = 90
EVAL_DAYS = 7


def split_by_time(
    frame: pd.DataFrame, train_days: int = TRAIN_DAYS, eval_days: int = EVAL_DAYS
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split on calendar days: the last ``eval_days`` days evaluate, the ``train_days`` before train.

    Same as the original 90 + 7 split of FreshRetailNet-50K. Earlier days are dropped
    and the two parts never share a day. Raises ``ValueError`` when the table does not
    reach back ``train_days + eval_days`` days.
    """
    if train_days < 1 or eval_days < 1:
        raise ValueError("train_days and eval_days must be positive")
    last = frame["date"].max()
    eval_start = last - pd.Timedelta(days=eval_days - 1)
    train_start = eval_start - pd.Timedelta(days=train_days)
    if frame["date"].min() > train_start:
        raise ValueError(
            f"need data from {train_start.date()} but the table starts {frame['date'].min().date()}"
        )
    train = frame[(frame["date"] >= train_start) & (frame["date"] < eval_start)]
    evaluation = frame[frame["date"] >= eval_start]
    return train, evaluation
