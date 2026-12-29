"""Promotion gate for candidate models."""

from __future__ import annotations

import math

MIN_AUC = 0.70
MIN_AUC_LIFT = 0.005


def decide_promotion(
    candidate_auc: float,
    production_auc: float | None,
    min_auc: float = MIN_AUC,
    min_lift: float = MIN_AUC_LIFT,
) -> dict[str, object]:
    if not math.isfinite(candidate_auc):
        return {
            "promote": False,
            "reason": "candidate AUC is not finite",
        }
    if production_auc is not None and not math.isfinite(production_auc):
        return {
            "promote": False,
            "reason": "production AUC is not finite",
        }
    if candidate_auc < min_auc:
        return {
            "promote": False,
            "reason": f"candidate AUC {candidate_auc:.4f} is below minimum {min_auc:.2f}",
        }
    if production_auc is None:
        return {
            "promote": True,
            "reason": "no production model is registered",
        }
    lift = candidate_auc - production_auc
    if lift >= min_lift:
        return {
            "promote": True,
            "reason": f"candidate AUC lift {lift:.4f} meets minimum {min_lift:.3f}",
        }
    return {
        "promote": False,
        "reason": f"candidate AUC lift {lift:.4f} is below minimum {min_lift:.3f}",
    }
