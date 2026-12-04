"""Model training orchestrator.

Trains and evaluates:
  * Primary model  (B1 -> B2+ within 30 days): WoE logistic-regression scorecard
    (primary interpretable model) + Random Forest and XGBoost challengers.
  * Secondary model (B0 -> B1+ within 30 days): WoE logistic-regression scorecard.

All preprocessing (WoE bins, one-hot encoding) is fit on TRAINING data only and
applied to validation / out-of-time test. Artefacts are persisted under models/
and reports/.
"""
from __future__ import annotations

import json
import sqlite3
import time

import joblib
import numpy as np
import pandas as pd

from src import config
from src.feature_engineering.build_features import (
    FEATURE_COLUMNS, CATEGORICAL_FEATURES, NUMERIC_FEATURES, build_features,
)
from src.feature_engineering.encoding import FeatureEncoder
from src.feature_engineering.target import add_targets, assign_split, primary_cohort, secondary_cohort
from src.scorecard.woe import WoEBinner, save_iv_table
from src.scorecard.scorecard_model import ScorecardModel
from src.models.challengers import train_random_forest, train_xgboost
from src.validation.metrics import classification_metrics, roc_curve_data, pr_curve_data, calibration_curve_data


def _load_features(conn: sqlite3.Connection) -> pd.DataFrame:
    path = config.DATA_PROCESSED_DIR / "features.csv"
    if path.exists():
        df = pd.read_csv(path)
        df["snapshot_date"] = pd.to_datetime(df["snapshot_date"])
        return df
    df = build_features(conn)
    df.to_csv(path, index=False)
    return df


def _prepare_cohort(df: pd.DataFrame, kind: str) -> dict:
    df = add_targets(df).pipe(assign_split)
    cohort = primary_cohort(df) if kind == "primary" else secondary_cohort(df)

    train = cohort[cohort["split"] == "train"]
    val = cohort[cohort["split"] == "validation"]
    test = cohort[cohort["split"] == "test"]
    return {
        "train": train, "val": val, "test": test,
        "y_train": train["primary_target"].astype(int) if kind == "primary" else train["secondary_target"].astype(int),
        "y_val": val["primary_target"].astype(int) if kind == "primary" else val["secondary_target"].astype(int),
        "y_test": test["primary_target"].astype(int) if kind == "primary" else test["secondary_target"].astype(int),
    }


def _fit_scorecard(data: dict) -> tuple:
    """Fit WoE binner + logistic scorecard on train; return (binner, model, transformed frames)."""
    binner = WoEBinner(n_bins=5).fit(
        data["train"], data["y_train"], NUMERIC_FEATURES, CATEGORICAL_FEATURES
    )
    X_train_woe = binner.transform(data["train"])[binner.woe_columns]
    X_val_woe = binner.transform(data["val"])[binner.woe_columns]
    X_test_woe = binner.transform(data["test"])[binner.woe_columns]

    model = ScorecardModel().fit(X_train_woe, data["y_train"])
    return binner, model, (X_train_woe, X_val_woe, X_test_woe)


def _evaluate_model(y_true, y_score) -> dict:
    return classification_metrics(y_true, y_score)


def train_primary(data: dict) -> dict:
    out = {}

    # ---- scorecard (WoE LR) --------------------------------------------------
    binner, scorecard, (Xtr, Xva, Xte) = _fit_scorecard(data)
    out["binner"] = binner
    out["scorecard"] = scorecard
    out["X_test_woe"] = Xte

    prob_train = scorecard.predict_proba(Xtr)
    prob_val = scorecard.predict_proba(Xva)
    prob_test = scorecard.predict_proba(Xte)

    out["metrics"] = {
        "scorecard": {
            "train": _evaluate_model(data["y_train"], prob_train),
            "validation": _evaluate_model(data["y_val"], prob_val),
            "test": _evaluate_model(data["y_test"], prob_test),
        }
    }
    out["curves"] = {
        "scorecard_test": {
            "roc": roc_curve_data(data["y_test"], prob_test),
            "pr": pr_curve_data(data["y_test"], prob_test),
            "calibration": calibration_curve_data(data["y_test"], prob_test),
        }
    }

    # ---- challengers on one-hot features -------------------------------------
    enc = FeatureEncoder().fit(data["train"])
    Xtr_raw, Xva_raw, Xte_raw = enc.transform(data["train"]), enc.transform(data["val"]), enc.transform(data["test"])
    out["encoder"] = enc

    rf = train_random_forest(Xtr_raw, data["y_train"])
    rf_test = rf.predict_proba(Xte_raw)[:, 1]
    rf_val = rf.predict_proba(Xva_raw)[:, 1]
    out["rf"] = rf
    out["metrics"]["random_forest"] = {
        "validation": _evaluate_model(data["y_val"], rf_val),
        "test": _evaluate_model(data["y_test"], rf_test),
    }
    out["curves"]["rf_test"] = {
        "roc": roc_curve_data(data["y_test"], rf_test),
        "pr": pr_curve_data(data["y_test"], rf_test),
        "calibration": calibration_curve_data(data["y_test"], rf_test),
    }

    xgb = train_xgboost(Xtr_raw, data["y_train"], Xva_raw, data["y_val"])
    xgb_test = xgb.predict_proba(Xte_raw)[:, 1]
    xgb_val = xgb.predict_proba(Xva_raw)[:, 1]
    out["xgb"] = xgb
    out["metrics"]["xgboost"] = {
        "validation": _evaluate_model(data["y_val"], xgb_val),
        "test": _evaluate_model(data["y_test"], xgb_test),
    }
    out["curves"]["xgb_test"] = {
        "roc": roc_curve_data(data["y_test"], xgb_test),
        "pr": pr_curve_data(data["y_test"], xgb_test),
        "calibration": calibration_curve_data(data["y_test"], xgb_test),
    }

    # challenger probabilities on test for ensemble/scoring later
    out["X_test_raw"] = Xte_raw
    out["y_test"] = data["y_test"].to_numpy()
    out["test_frame"] = data["test"].reset_index(drop=True)
    out["prob_test"] = {"scorecard": prob_test, "rf": rf_test, "xgb": xgb_test}

    # ---- PSI over time (scorecard scores on the full primary cohort) ---------
    # reference = training scores; compare each validation/test month.
    cohort_scores = pd.DataFrame({
        "snapshot_date": data["test"]["snapshot_date"],
        "score": scorecard.score_points(Xte),
    })
    ref_scores = scorecard.score_points(Xtr)
    # PSI for each test month vs training reference
    out["psi"] = {}
    for month, grp in cohort_scores.groupby("snapshot_date"):
        from src.validation.psi import psi
        out["psi"][str(month.date())] = psi(ref_scores, grp["score"].to_numpy())

    return out


def train_secondary(data: dict) -> dict:
    binner, scorecard, (Xtr, Xva, Xte) = _fit_scorecard(data)
    prob_train = scorecard.predict_proba(Xtr)
    prob_val = scorecard.predict_proba(Xva)
    prob_test = scorecard.predict_proba(Xte)
    return {
        "binner": binner,
        "scorecard": scorecard,
        "metrics": {
            "train": _evaluate_model(data["y_train"], prob_train),
            "validation": _evaluate_model(data["y_val"], prob_val),
            "test": _evaluate_model(data["y_test"], prob_test),
        },
        "curves": {
            "roc": roc_curve_data(data["y_test"], prob_test),
            "pr": pr_curve_data(data["y_test"], prob_test),
            "calibration": calibration_curve_data(data["y_test"], prob_test),
        },
        "y_test": data["y_test"].to_numpy(),
        "prob_test": prob_test,
    }


def train_all(conn: sqlite3.Connection, save: bool = True) -> dict:
    t0 = time.time()
    df = _load_features(conn)
    print(f"[train] features loaded ({len(df):,} rows) in {time.time()-t0:.1f}s")

    primary = _prepare_cohort(df, "primary")
    secondary = _prepare_cohort(df, "secondary")
    print(f"[train] primary cohort {len(primary['train'])+len(primary['val'])+len(primary['test']):,} "
          f"(train {len(primary['train']):,} / val {len(primary['val']):,} / test {len(primary['test']):,})")
    print(f"[train] secondary cohort {len(secondary['train']):,} train")

    print("[train] training primary scorecard + challengers ...")
    primary_result = train_primary(primary)

    print("[train] training secondary scorecard ...")
    secondary_result = train_secondary(secondary)

    result = {"primary": primary_result, "secondary": secondary_result,
              "feature_columns": FEATURE_COLUMNS,
              "numeric_features": NUMERIC_FEATURES,
              "categorical_features": CATEGORICAL_FEATURES}

    if save:
        _save_artefacts(result)
    print(f"[train] done in {time.time()-t0:.1f}s")
    return result


def _save_artefacts(result: dict) -> None:
    p = result["primary"]
    s = result["secondary"]

    joblib.dump({"binner": p["binner"], "scorecard": p["scorecard"],
                 "encoder": p["encoder"]}, config.MODELS_DIR / "primary_scorecard.joblib")
    joblib.dump(p["rf"], config.MODELS_DIR / "challenger_rf.joblib")
    joblib.dump(p["xgb"], config.MODELS_DIR / "challenger_xgb.joblib")
    joblib.dump({"binner": s["binner"], "scorecard": s["scorecard"]},
                config.MODELS_DIR / "secondary_scorecard.joblib")

    joblib.dump({
        "feature_columns": result["feature_columns"],
        "numeric_features": result["numeric_features"],
        "categorical_features": result["categorical_features"],
    }, config.MODELS_DIR / "feature_metadata.joblib")

    save_iv_table(p["binner"])

    # coefficient report
    p["scorecard"].coefficient_report.to_csv(
        config.REPORTS_DIR / "scorecard_coefficients.csv", index=False
    )

    # metrics json (cumulative-gains arrays are dropped: they are bulky and can be
    # recomputed on demand; the dashboard uses the scalar metrics)
    def _strip_gains(obj):
        if isinstance(obj, dict):
            return {k: _strip_gains(v) for k, v in obj.items() if k != "cumulative_gains"}
        if isinstance(obj, list):
            return [_strip_gains(v) for v in obj]
        return obj

    metrics_out = {
        "primary": p["metrics"],
        "secondary": s["metrics"],
        "selected_model": "scorecard",
    }
    (config.REPORTS_DIR / "model_metrics.json").write_text(
        json.dumps(_strip_gains(metrics_out), indent=2, default=float), encoding="utf-8"
    )

    # test predictions (scorecard) with scores + probabilities
    test_frame = p["test_frame"].copy()
    test_frame["predicted_probability"] = p["prob_test"]["scorecard"]
    test_frame["scorecard_points"] = p["scorecard"].score_points(p["X_test_woe"])
    test_frame["rf_probability"] = p["prob_test"]["rf"]
    test_frame["xgb_probability"] = p["prob_test"]["xgb"]
    cols = ["loan_id", "borrower_id", "snapshot_date", "dpd_bucket", "primary_target",
            "predicted_probability", "scorecard_points", "rf_probability", "xgb_probability"]
    test_frame[cols].to_csv(config.REPORTS_DIR / "model_predictions_test.csv", index=False)

    # PSI table
    psi_rows = [{"period": k, **v} for k, v in p["psi"].items()]
    pd.DataFrame(psi_rows).to_csv(config.REPORTS_DIR / "psi_over_time.csv", index=False)

    print("[train] artefacts saved under models/ and reports/")


if __name__ == "__main__":
    from src.database.schema import connect
    conn = connect()
    res = train_all(conn)
    print("\n=== PRIMARY TEST METRICS (out-of-time) ===")
    for model, m in res["primary"]["metrics"].items():
        print(f"{model:14s} AUC={m['test']['roc_auc']:.4f} Gini={m['test']['gini']:.4f} "
              f"KS={m['test']['ks']:.4f} Brier={m['test']['brier']:.4f} "
              f"Prec={m['test']['precision']:.4f} Rec={m['test']['recall']:.4f}")
    print("\n=== SECONDARY TEST METRICS ===")
    m = res["secondary"]["metrics"]["test"]
    print(f"AUC={m['roc_auc']:.4f} Gini={m['gini']:.4f} KS={m['ks']:.4f} Brier={m['brier']:.4f}")
    conn.close()
