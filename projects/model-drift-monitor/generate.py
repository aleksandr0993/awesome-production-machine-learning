"""Seeded tabular windows for drift monitoring."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_SEED = 33
FEATURE_COLUMNS = ["amount", "tenure_months", "txn_count", "recency_days"]


def generate_window(
    n_rows: int = 800,
    seed: int = DEFAULT_SEED,
    drifted: bool = False,
) -> pd.DataFrame:
    if n_rows < 50:
        raise ValueError("n_rows must be at least 50")

    rng = np.random.default_rng(seed)
    amount = rng.normal(120 if not drifted else 175, 25, n_rows).clip(1, None)
    tenure = rng.normal(18, 6, n_rows).clip(0, None)
    txn_count = rng.poisson(6 if not drifted else 3, n_rows)
    recency = rng.normal(7 if not drifted else 16, 3, n_rows).clip(0, None)

    logit = -3.6 + 0.028 * amount - 0.09 * tenure + 0.20 * recency - 0.18 * txn_count
    probability = 1.0 / (1.0 + np.exp(-logit))
    label = (rng.random(n_rows) < probability).astype(int)

    return pd.DataFrame(
        {
            "amount": np.round(amount, 3),
            "tenure_months": np.round(tenure, 3),
            "txn_count": txn_count.astype(int),
            "recency_days": np.round(recency, 3),
            "label": label,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate reference and current windows")
    parser.add_argument("--rows", type=int, default=800)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output-dir", type=Path, default=Path("data/generated"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    generate_window(n_rows=args.rows, seed=args.seed, drifted=False).to_csv(
        args.output_dir / "reference.csv", index=False
    )
    generate_window(n_rows=args.rows, seed=args.seed + 1, drifted=False).to_csv(
        args.output_dir / "current_stable.csv", index=False
    )
    generate_window(n_rows=args.rows, seed=args.seed + 2, drifted=True).to_csv(
        args.output_dir / "current_drifted.csv", index=False
    )
    print(f"wrote windows to {args.output_dir}")


if __name__ == "__main__":
    main()
