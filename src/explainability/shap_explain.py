"""SHAP explainability outputs.

Computes SHAP values for the logistic-regression scorecard (LinearExplainer)
and XGBoost challenger (TreeExplainer), persists global importance and summary
plots, and exposes per-account explanation helpers used by the dashboard.

SHAP is presented as a decomposition of a prediction, NOT as causal evidence.
"""
from __future__ import annotations

import os

# Matplotlib cache dir must be writable (sandboxed home is not).
os.environ.setdefault("MPLCONFIGDIR", str(__import__("tempfile").gettempdir()))

import joblib
import numpy as np
import pandas as pd
import shap

from src import config


def load_primary_package() -> dict:
    return joblib.load(config.MODELS_DIR / "primary_scorecard.joblib")


def _woe_display_name(col: str) -> str:
    return col.replace("WOE_", "")


def compute_scorecard_shap(binner, scorecard, X_woe: pd.DataFrame):
    explainer = shap.LinearExplainer(scorecard.model, X_woe)
    shap_values = explainer.shap_values(X_woe)
    return np.asarray(shap_values), float(explainer.expected_value)


def compute_xgb_shap(xgb, X_raw: np.ndarray):
    explainer = shap.TreeExplainer(xgb)
    shap_values = explainer.shap_values(X_raw)
    return np.asarray(shap_values), float(explainer.expected_value)


def _importance_table(feature_names, shap_values) -> pd.DataFrame:
    mean_abs = np.abs(shap_values).mean(axis=0)
    return pd.DataFrame({
        "feature": list(feature_names),
        "mean_abs_shap": mean_abs,
    }).sort_values("mean_abs_shap", ascending=False).reset_index(drop=True)


def generate_shap_artefacts() -> dict:
    """Compute SHAP for both models on the out-of-time test set and save outputs."""
    pkg = load_primary_package()
    binner, scorecard, encoder = pkg["binner"], pkg["scorecard"], pkg["encoder"]

    # load features + targets (test split) via the training pipeline
    from src.database.schema import connect
    from src.feature_engineering.build_features import FEATURE_COLUMNS
    from src.feature_engineering.target import add_targets, assign_split, primary_cohort

    conn = connect()
    from src.models.train import _load_features
    df = _load_features(conn)
    conn.close()

    df = add_targets(df).pipe(assign_split)
    test = primary_cohort(df)[lambda d: d["split"] == "test"].reset_index(drop=True)

    X_woe = binner.transform(test)[binner.woe_columns]
    X_raw = encoder.transform(test)

    # scorecard (LR) SHAP
    sc_shap, sc_base = compute_scorecard_shap(binner, scorecard, X_woe)
    sc_names = [_woe_display_name(c) for c in binner.woe_columns]
    sc_imp = _importance_table(sc_names, sc_shap)

    # xgboost SHAP
    xgb = joblib.load(config.MODELS_DIR / "challenger_xgb.joblib")
    xgb_shap, xgb_base = compute_xgb_shap(xgb, X_raw)
    # one-hot feature names
    ohe_names = list(encoder.ohe.get_feature_names_out(encoder.ohe.feature_names_in_))
    raw_names = [f for f in FEATURE_COLUMNS if f not in ("industry_sector", "enterprise_category", "state")]
    xgb_names = raw_names + ohe_names
    xgb_imp = _importance_table(xgb_names, xgb_shap)

    # persist
    sc_imp.to_csv(config.REPORTS_DIR / "shap_scorecard_importance.csv", index=False)
    xgb_imp.to_csv(config.REPORTS_DIR / "shap_xgb_importance.csv", index=False)
    np.save(config.REPORTS_DIR / "shap_scorecard_values.npy", sc_shap)
    np.save(config.REPORTS_DIR / "shap_xgb_values.npy", xgb_shap)
    np.save(config.REPORTS_DIR / "shap_scorecard_base.npy", np.array([sc_base]))

    # summary plots (static PNGs)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 8))
    shap.summary_plot(sc_shap, X_woe, feature_names=sc_names, show=False)
    plt.tight_layout()
    fig.savefig(config.REPORTS_DIR / "shap_summary_scorecard.png", dpi=110)
    plt.close("all")

    fig, ax = plt.subplots(figsize=(10, 8))
    shap.summary_plot(xgb_shap, X_raw, feature_names=xgb_names, show=False, max_display=20)
    plt.tight_layout()
    fig.savefig(config.REPORTS_DIR / "shap_summary_xgb.png", dpi=110)
    plt.close("all")

    return {
        "scorecard_importance": sc_imp,
        "xgb_importance": xgb_imp,
        "scorecard_base": sc_base,
        "xgb_base": xgb_base,
    }


def explain_scorecard_account(binner, scorecard, features: dict) -> dict:
    """Per-account explanation for the scorecard (coefficient-based contributions).

    ``features`` is a dict of raw feature values for one account-month. Returns
    each feature's contribution to the log-odds, the predicted probability, and
    the scorecard points. This is exactly the linear-model SHAP decomposition.
    """
    from src.feature_engineering.build_features import CATEGORICAL_FEATURES, NUMERIC_FEATURES
    row = pd.DataFrame([features])
    # ensure all numeric features present (fill missing with 0)
    for c in NUMERIC_FEATURES:
        if c not in row.columns:
            row[c] = 0.0
    for c in CATEGORICAL_FEATURES:
        if c not in row.columns:
            row[c] = "MISSING"

    woe_row = binner.transform(row)
    woe_vals = woe_row[binner.woe_columns].iloc[0]

    coefs = dict(zip(scorecard.features, scorecard.model.coef_[0]))
    contributions = {}
    for col in binner.woe_columns:
        feat = _woe_display_name(col)
        contributions[feat] = float(coefs[col] * woe_vals[col])

    logit = scorecard.intercept + sum(contributions.values())
    prob = 1.0 / (1.0 + np.exp(-logit))
    points = float(scorecard.A - scorecard.B * logit)

    return {
        "contributions": contributions,
        "intercept": scorecard.intercept,
        "logit": float(logit),
        "probability": float(prob),
        "scorecard_points": points,
    }


if __name__ == "__main__":
    res = generate_shap_artefacts()
    print("Scorecard SHAP importance (top 10):")
    print(res["scorecard_importance"].head(10).round(4).to_string(index=False))
    print("\nXGBoost SHAP importance (top 10):")
    print(res["xgb_importance"].head(10).round(4).to_string(index=False))
