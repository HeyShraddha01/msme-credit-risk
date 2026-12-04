"""Model, target, leakage and metric-correctness tests."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import config
from src.feature_engineering.build_features import FEATURE_COLUMNS, CATEGORICAL_FEATURES
from src.feature_engineering.target import add_targets, assign_split, primary_cohort
from src.validation.metrics import classification_metrics, _ks_statistic
from src.validation.psi import psi
from src.scorecard.woe import WoEBinner


# ---------------------------------------------------------------------------
# Leakage / target / split
# ---------------------------------------------------------------------------
def test_no_leakage_columns_in_features():
    banned = {"loan_id", "borrower_id", "snapshot_date", "dpd_bucket", "dpd",
              "primary_target", "secondary_target", "next_bucket",
              "business_name", "payment_date", "due_date", "interaction_date"}
    overlap = set(FEATURE_COLUMNS) & banned
    assert not overlap, f"Leakage-prone columns in features: {overlap}"


def test_target_construction():
    df = pd.DataFrame({
        "loan_id": ["L1"] * 4,
        "snapshot_date": pd.to_datetime(["2024-01-31", "2024-02-29", "2024-03-31", "2024-04-30"]),
        "dpd_bucket": ["B1", "B2", "B0", "B1"],
        "dpd": [20, 45, 0, 10],
    })
    out = add_targets(df)
    # B1 at month0 -> next B2 (roll) => target 1
    assert out.iloc[0]["primary_target"] == 1
    # B2 at month1 -> not eligible (NaN)
    assert pd.isna(out.iloc[1]["primary_target"])
    # B0 at month2 -> next B1 => secondary target 1
    assert out.iloc[2]["secondary_target"] == 1
    # B1 at month3 (last month) -> no next => NaN
    assert pd.isna(out.iloc[3]["primary_target"])


def test_chronological_split_boundaries():
    df = pd.DataFrame({
        "snapshot_date": pd.to_datetime(["2024-01-31", "2024-02-29", "2024-06-30", "2024-10-31"]),
    })
    out = assign_split(df)
    assert list(out["split"]) == ["train", "validation", "test", "excluded"]


# ---------------------------------------------------------------------------
# Metric correctness
# ---------------------------------------------------------------------------
def test_gini_formula():
    y = np.array([0, 0, 1, 1])
    s = np.array([0.1, 0.3, 0.7, 0.9])
    m = classification_metrics(y, s)
    assert m["gini"] == pytest.approx(2 * m["roc_auc"] - 1)


def test_ks_perfect_separation():
    y = np.array([0, 0, 1, 1])
    s = np.array([0.0, 0.1, 0.9, 1.0])
    ks, _ = _ks_statistic(y, s)
    assert ks == pytest.approx(1.0)


def test_probabilities_in_unit_interval():
    y = np.array([0, 1, 0, 1])
    s = np.array([0.05, 0.2, 0.8, 0.95])
    m = classification_metrics(y, s)
    # classification_metrics doesn't clip; probabilities must already be in [0,1]
    assert np.all((s >= 0) & (s <= 1))
    assert 0 <= m["roc_auc"] <= 1


def test_psi_identical_distributions_is_zero():
    r = np.random.default_rng(0).normal(size=1000)
    assert psi(r, r)["psi"] == pytest.approx(0.0, abs=1e-6)


def test_psi_detects_shift():
    r = np.random.default_rng(0).normal(0, 1, 1000)
    c = np.random.default_rng(1).normal(0.6, 1, 1000)
    assert psi(r, c)["psi"] > 0.1


# ---------------------------------------------------------------------------
# WoE / preprocessing fit-on-train-only
# ---------------------------------------------------------------------------
def test_woe_binner_transform_does_not_refit():
    df = pd.DataFrame({
        "x": np.concatenate([np.random.default_rng(0).normal(0, 1, 200),
                             np.random.default_rng(1).normal(2, 1, 200)]),
        "cat": ["A"] * 200 + ["B"] * 200,
    })
    y = pd.Series(np.array([0] * 100 + [1] * 100 + [0] * 50 + [1] * 150))
    binner = WoEBinner(n_bins=4).fit(df, y, ["x"], ["cat"])
    bins_before = {f: dict(s["table"]["woe"]) for f, s in binner.bins.items()}
    _ = binner.transform(pd.DataFrame({"x": [0.1, 1.0], "cat": ["A", "C"]}))
    bins_after = {f: dict(s["table"]["woe"]) for f, s in binner.bins.items()}
    assert bins_before == bins_after  # transform must not mutate/refit bins


def test_scorecard_predict_proba_range():
    if not (config.MODELS_DIR / "primary_scorecard.joblib").exists():
        pytest.skip("Models not trained.")
    import joblib
    pkg = joblib.load(config.MODELS_DIR / "primary_scorecard.joblib")
    binner, scorecard = pkg["binner"], pkg["scorecard"]
    row = {c: 0.0 for c in FEATURE_COLUMNS}
    for c in CATEGORICAL_FEATURES:
        row[c] = "Retail Trade" if c == "industry_sector" else "Micro"
    df = pd.DataFrame([row])
    woe = binner.transform(df)[binner.woe_columns]
    p = scorecard.predict_proba(woe)
    assert np.all((p >= 0) & (p <= 1))
