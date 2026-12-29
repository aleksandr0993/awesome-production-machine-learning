"""Seeded warehouse stockout-risk data for scheduled retraining."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SEED = 21
FEATURE_COLUMNS = [
    "inventory",
    "inbound",
    "demand_7d",
    "lead_time_days",
    "promo",
]
REQUIRED_COLUMNS = ["as_of_date", *FEATURE_COLUMNS, "stockout"]


def generate_stockout_frame(
    n_rows: int = 1200,
    seed: int = DEFAULT_SEED,
    start_date: str = "2025-01-01",
    drift: bool = False,
) -> pd.DataFrame:
    if n_rows < 100:
        raise ValueError("n_rows must be at least 100")

    rng = np.random.default_rng(seed)
    dates = pd.date_range(start_date, periods=n_rows, freq="h")
    inventory = rng.normal(40 if not drift else 28, 12, n_rows).clip(0, None)
    inbound = rng.normal(8, 3, n_rows).clip(0, None)
    demand_7d = rng.normal(35 if not drift else 48, 8, n_rows).clip(1, None)
    lead_time = rng.integers(1, 8, n_rows)
    promo = (rng.random(n_rows) < 0.12).astype(int)

    logit = (
        -3.1
        + 0.07 * demand_7d
        - 0.08 * inventory
        - 0.06 * inbound
        + 0.28 * lead_time
        + 0.9 * promo
    )
    probability = 1.0 / (1.0 + np.exp(-logit))
    stockout = (rng.random(n_rows) < probability).astype(int)

    return pd.DataFrame(
        {
            "as_of_date": dates.strftime("%Y-%m-%d %H:%M:%S"),
            "inventory": np.round(inventory, 3),
            "inbound": np.round(inbound, 3),
            "demand_7d": np.round(demand_7d, 3),
            "lead_time_days": lead_time,
            "promo": promo,
            "stockout": stockout,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic stockout data")
    parser.add_argument("--rows", type=int, default=1200)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--drift", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("data/generated/stockout.csv"))
    args = parser.parse_args()
    frame = generate_stockout_frame(n_rows=args.rows, seed=args.seed, drift=args.drift)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    print(f"wrote {len(frame)} rows to {args.output}")


if __name__ == "__main__":
    main()
