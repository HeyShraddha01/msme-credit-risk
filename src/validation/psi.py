"""Population Stability Index (PSI).

Compares a reference (development) population distribution with a scoring
population using FIXED reference-population bins (quantile bins fit on the
reference scores only). Warning thresholds are internal monitoring conventions,
not universal regulatory standards.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Internal monitoring conventions (explicitly NOT regulatory standards).
PSI_WARNING = 0.10
PSI_ALERT = 0.25


def psi(reference: np.ndarray, current: np.ndarray, n_bins: int = 10) -> dict:
    """Compute PSI using fixed bins derived from the reference distribution."""
    reference = np.asarray(reference, dtype=float)
    current = np.asarray(current, dtype=float)

    edges = np.unique(np.quantile(reference, np.linspace(0, 1, n_bins + 1)))
    edges[0] = -np.inf
    edges[-1] = np.inf

    ref_hist, _ = np.histogram(reference, bins=edges)
    cur_hist, _ = np.histogram(current, bins=edges)

    ref_p = ref_hist / ref_hist.sum()
    cur_p = cur_hist / cur_hist.sum()

    # Laplace smoothing to avoid division by zero.
    ref_p = (ref_hist + 0.5) / (ref_hist.sum() + 0.5 * n_bins)
    cur_p = (cur_hist + 0.5) / (cur_hist.sum() + 0.5 * n_bins)

    with np.errstate(divide="ignore", invalid="ignore"):
        ratios = np.where(cur_p > 0, cur_p / ref_p, 0.0)
        contrib = np.where((ref_p > 0) & (cur_p > 0),
                           (cur_p - ref_p) * np.log(ratios), 0.0)

    psi_value = float(np.sum(contrib))
    if psi_value >= PSI_ALERT:
        band = "Alert"
    elif psi_value >= PSI_WARNING:
        band = "Warning"
    else:
        band = "Stable"

    return {
        "psi": psi_value,
        "band": band,
        "bin_edges": edges.tolist(),
        "reference_distribution": (ref_hist / ref_hist.sum()).tolist(),
        "current_distribution": (cur_hist / cur_hist.sum()).tolist(),
    }


def psi_over_time(scores: pd.DataFrame, date_col: str, score_col: str,
                  reference_mask: pd.Series) -> pd.DataFrame:
    """PSI of each period vs the reference period."""
    ref = scores.loc[reference_mask, score_col].to_numpy()
    rows = []
    for period, grp in scores.groupby(date_col, sort=True):
        r = psi(ref, grp[score_col].to_numpy())
        rows.append({"period": str(period), "psi": r["psi"], "band": r["band"]})
    return pd.DataFrame(rows)
