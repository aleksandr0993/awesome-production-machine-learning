"""Seeded daily demand generator with seasonality, trend, and promo shocks."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SEED = 7
DEFAULT_DAYS = 730
START_DATE = "2024-01-01"


def generate_demand(n_days: int = DEFAULT_DAYS, seed: int = DEFAULT_SEED) -> pd.DataFrame:
    if n_days < 1:
        raise ValueError("n_days must be at least 1")

    rng = np.random.default_rng(seed)
    dates = pd.date_range(START_DATE, periods=n_days, freq="D")
    t = np.arange(n_days)
    weekly = 12.0 * np.sin(2.0 * np.pi * t / 7.0)
    yearly = 8.0 * np.sin(2.0 * np.pi * t / 365.25)
    trend = 0.02 * t
    promo = (rng.random(n_days) < 0.08).astype(int)
    noise = rng.normal(0.0, 3.0, n_days)
    demand = 80.0 + weekly + yearly + trend + promo * 18.0 + noise
    demand = np.clip(demand, 1.0, None)

    return pd.DataFrame(
        {
            "date": dates.strftime("%Y-%m-%d"),
            "promo": promo,
            "demand": np.round(demand, 3),
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic daily demand")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=Path("data/generated/demand.csv"))
    args = parser.parse_args()

    frame = generate_demand(n_days=args.days, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    print(f"wrote {len(frame)} rows to {args.output}")


if __name__ == "__main__":
    main()
