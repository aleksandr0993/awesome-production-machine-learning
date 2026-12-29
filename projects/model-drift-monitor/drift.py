"""PSI, KS, prediction drift, and delayed-label performance checks."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from generate import FEATURE_COLUMNS

PSI_THRESHOLD = 0.20
KS_THRESHOLD = 0.15
PREDICTION_PSI_THRESHOLD = 0.20
AUC_DROP_THRESHOLD = 0.08


def _psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    quantiles = np.linspace(0, 1, bins + 1)
    edges = np.unique(np.quantile(reference, quantiles))
    if len(edges) < 3:
        edges = np.linspace(reference.min(), reference.max() + 1e-9, bins + 1)
    ref_counts, _ = np.histogram(reference, bins=edges)
    cur_counts, _ = np.histogram(current, bins=edges)
    # np.histogram drops values outside the reference edges. Count those
    # observations in underflow and overflow bins so a tail shift is visible.
    ref_counts = np.concatenate(
        ([np.sum(reference < edges[0])], ref_counts, [np.sum(reference > edges[-1])])
    )
    cur_counts = np.concatenate(
        ([np.sum(current < edges[0])], cur_counts, [np.sum(current > edges[-1])])
    )
    ref_pct = np.clip(ref_counts / max(ref_counts.sum(), 1), 1e-6, None)
    cur_pct = np.clip(cur_counts / max(cur_counts.sum(), 1), 1e-6, None)
    return float(np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct)))


def feature_drift(reference: pd.DataFrame, current: pd.DataFrame) -> list[dict]:
    rows = []
    for column in FEATURE_COLUMNS:
        ref = reference[column].to_numpy(dtype=float)
        cur = current[column].to_numpy(dtype=float)
        psi = _psi(ref, cur)
        ks = float(ks_2samp(ref, cur).statistic)
        rows.append(
            {
                "feature": column,
                "psi": psi,
                "ks": ks,
                "drifted": bool(psi >= PSI_THRESHOLD or ks >= KS_THRESHOLD),
            }
        )
    return rows


def prediction_drift(reference_scores: np.ndarray, current_scores: np.ndarray) -> dict:
    psi = _psi(reference_scores, current_scores)
    ks = float(ks_2samp(reference_scores, current_scores).statistic)
    return {
        "psi": psi,
        "ks": ks,
        "drifted": bool(psi >= PREDICTION_PSI_THRESHOLD or ks >= KS_THRESHOLD),
    }


def _require_binary_labels(labels: np.ndarray, window_name: str) -> np.ndarray:
    values = pd.Series(labels)
    if values.isna().any():
        raise ValueError(f"{window_name} labels are required for the delayed-label check")
    numeric = values.astype(int)
    unique = set(numeric.unique())
    if not unique.issubset({0, 1}):
        raise ValueError(f"{window_name} labels must be 0 or 1")
    if len(unique) < 2:
        raise ValueError(f"{window_name} labels must contain both classes")
    return numeric.to_numpy()


def delayed_label_check(
    reference_labels: np.ndarray,
    reference_scores: np.ndarray,
    current_labels: np.ndarray | None,
    current_scores: np.ndarray,
) -> dict | None:
    if current_labels is None:
        return None
    from sklearn.metrics import roc_auc_score

    reference_labels = _require_binary_labels(reference_labels, "reference")
    current_labels = _require_binary_labels(current_labels, "current")
    reference_auc = float(roc_auc_score(reference_labels, reference_scores))
    current_auc = float(roc_auc_score(current_labels, current_scores))
    drop = reference_auc - current_auc
    return {
        "reference_auc": reference_auc,
        "current_auc": current_auc,
        "auc_drop": drop,
        "drifted": bool(drop >= AUC_DROP_THRESHOLD),
    }
