"""Model validation metrics: discrimination, calibration, ranking.

Implements ROC-AUC, Gini, KS, precision/recall/F1, confusion matrix, Brier,
calibration, lift and cumulative gains. Accuracy is reported but never used as
the headline metric (classes are imbalanced).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn import metrics as skm
from sklearn.calibration import calibration_curve as _calibration_curve


def _ks_statistic(y_true, y_score) -> tuple:
    """KS = max separation between cumulative event and non-event distributions."""
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)
    if len(np.unique(y_true)) < 2:
        return 0.0, 0.0
    fpr, tpr, thresholds = skm.roc_curve(y_true, y_score)
    ks = float(np.max(np.abs(tpr - fpr)))
    return ks, float(thresholds[np.argmax(np.abs(tpr - fpr))])


def classification_metrics(y_true, y_score, threshold: float = 0.5) -> dict:
    y_true = np.asarray(y_true, dtype=int)
    y_score = np.asarray(y_score, dtype=float)

    auc = float(skm.roc_auc_score(y_true, y_score)) if len(np.unique(y_true)) > 1 else 0.0
    gini = 2 * auc - 1
    ks, ks_thr = _ks_statistic(y_true, y_score)

    y_pred = (y_score >= threshold).astype(int)
    cm = skm.confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    accuracy = (tp + tn) / cm.sum()
    brier = float(skm.brier_score_loss(y_true, y_score))

    # precision & recall at top-risk decile
    if len(y_true) >= 10:
        dec = pd.qcut(y_score, 10, labels=False, duplicates="drop")
        top = dec == dec.max()
        if top.sum() > 0:
            tp_top = int((y_true[top] == 1).sum())
            n_top = int(top.sum())
            prec_top = tp_top / n_top if n_top else 0.0
            rec_top = tp_top / int((y_true == 1).sum()) if (y_true == 1).sum() else 0.0
        else:
            prec_top = rec_top = np.nan
    else:
        prec_top = rec_top = np.nan

    # lift & cumulative gains
    lift_top, cum_gains = _lift_and_gains(y_true, y_score)

    return {
        "roc_auc": auc,
        "gini": gini,
        "ks": ks,
        "ks_threshold": float(ks_thr),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
        "brier": brier,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "n": int(len(y_true)),
        "positive_rate": float(y_true.mean()),
        "precision_at_top_decile": prec_top,
        "recall_at_top_decile": rec_top,
        "lift_at_top_decile": float(lift_top) if np.isfinite(lift_top) else None,
        "cumulative_gains": cum_gains,
    }


def _lift_and_gains(y_true, y_score) -> tuple:
    n = len(y_true)
    n_pos = int((y_true == 1).sum())
    order = np.argsort(-y_score)
    sorted_y = y_true[order]
    cum_pos = np.cumsum(sorted_y)
    cum_gains = [float(c / n_pos) for c in cum_pos] if n_pos else []
    base_rate = n_pos / n if n else 0.0
    # top decile lift
    k = max(1, n // 10)
    top_pos = int(sorted_y[:k].sum())
    lift = (top_pos / k) / base_rate if base_rate else float("nan")
    return lift, cum_gains


def roc_curve_data(y_true, y_score) -> dict:
    if len(np.unique(y_true)) < 2:
        return {"fpr": [], "tpr": [], "thresholds": []}
    fpr, tpr, thr = skm.roc_curve(y_true, y_score)
    return {"fpr": fpr.tolist(), "tpr": tpr.tolist(), "thresholds": thr.tolist()}


def pr_curve_data(y_true, y_score) -> dict:
    if len(np.unique(y_true)) < 2:
        return {"precision": [], "recall": [], "thresholds": []}
    p, r, thr = skm.precision_recall_curve(y_true, y_score)
    return {"precision": p.tolist(), "recall": r.tolist(), "thresholds": thr.tolist()}


def calibration_curve_data(y_true, y_score, n_bins: int = 10) -> dict:
    if len(np.unique(y_true)) < 2:
        return {"prob_true": [], "prob_pred": []}
    pt, pp = _calibration_curve(y_true, y_score, n_bins=n_bins, strategy="uniform")
    return {"prob_true": pt.tolist(), "prob_pred": pp.tolist()}
