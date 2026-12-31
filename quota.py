"""Evaluate verified allowance snapshots without contacting a provider."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite
from typing import Mapping, Tuple


@dataclass(frozen=True)
class Reading:
    used_percent: float
    observed_at: datetime
    resets_at: datetime


@dataclass(frozen=True)
class Decision:
    warnings: Tuple[str, ...]
    stopped: Tuple[str, ...]
    unverified: Tuple[str, ...]
    subscription_verified: bool

    @property
    def eligible(self):
        return self.subscription_verified and not (self.stopped or self.unverified)


def assess(required_windows, readings: Mapping[str, Reading], *,
           subscription_verified: bool, now: datetime, max_age: timedelta):
    """Assess all applicable windows with an explicit snapshot freshness limit."""
    warnings, stopped, unverified = [], [], []
    windows = tuple(dict.fromkeys(required_windows))
    if not windows:
        raise ValueError("Specify the applicable quota windows")
    if max_age <= timedelta(0):
        raise ValueError("Maximum reading age must be positive")
    for window in windows:
        reading = readings.get(window)
        if reading is None or not (
            now - max_age <= reading.observed_at <= now < reading.resets_at
            and isfinite(reading.used_percent)
            and 0 <= reading.used_percent <= 100
        ):
            unverified.append(window)
        elif reading.used_percent >= 95:
            stopped.append(window)
        elif reading.used_percent >= 80:
            warnings.append(window)
    return Decision(tuple(warnings), tuple(stopped), tuple(unverified),
                    subscription_verified)
