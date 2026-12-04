"""Cached data-access layer for the Streamlit dashboard.

All data is loaded from the SQLite database and persisted model artefacts. Heavy
frames are cached so filter changes never trigger re-loading or re-training.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

from src import config

DB_PATH = str(config.DB_PATH)


# ---------------------------------------------------------------------------
# Connection & models (cached resources)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _generate_database_if_missing() -> None:
    if Path(DB_PATH).exists():
        return

    from src.data_generation.generate import generate_all
    from src.database.loader import build_database
    from src.data_quality.checks import write_quality_report

    generate_all(verbose=False)
    conn = build_database()
    try:
        write_quality_report(conn)
    finally:
        conn.close()


def ensure_database() -> None:
    """Generate the synthetic portfolio on a fresh Streamlit Cloud instance."""
    if Path(DB_PATH).exists():
        return
    with st.status("Preparing the synthetic portfolio for this app instance…", expanded=True) as status:
        status.write("Generating borrower, loan, repayment, and collection records.")
        status.write("The first launch can take a few minutes while the portfolio is created.")
        _generate_database_if_missing()
        status.update(label="Synthetic portfolio is ready.", state="complete", expanded=False)


@st.cache_resource(show_spinner=False)
def _train_models_if_missing() -> None:
    primary = config.MODELS_DIR / "primary_scorecard.joblib"
    secondary = config.MODELS_DIR / "secondary_scorecard.joblib"
    metrics = config.REPORTS_DIR / "model_metrics.json"
    if primary.exists() and secondary.exists() and metrics.exists():
        return

    from src.database.schema import connect
    from src.models.train import train_all

    conn = connect()
    try:
        train_all(conn)
    finally:
        conn.close()


def ensure_model_artifacts() -> None:
    """Train the models once when a chapter needs scores or validation output."""
    primary = config.MODELS_DIR / "primary_scorecard.joblib"
    secondary = config.MODELS_DIR / "secondary_scorecard.joblib"
    metrics = config.REPORTS_DIR / "model_metrics.json"
    if primary.exists() and secondary.exists() and metrics.exists():
        return
    with st.status("Training risk models for this app instance…", expanded=True) as status:
        status.write("Building features and fitting scorecards and benchmark models.")
        status.write("The first model view can take several minutes to prepare.")
        _train_models_if_missing()
        status.update(label="Risk models and validation reports are ready.", state="complete", expanded=False)


@st.cache_resource(show_spinner=False)
def get_db() -> sqlite3.Connection:
    if not Path(DB_PATH).exists():
        raise FileNotFoundError("Portfolio data is not initialized. Start the app through app/streamlit_app.py.")
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@st.cache_resource(show_spinner=False)
def load_models() -> dict:
    primary = joblib.load(config.MODELS_DIR / "primary_scorecard.joblib")
    secondary = joblib.load(config.MODELS_DIR / "secondary_scorecard.joblib")
    try:
        rf = joblib.load(config.MODELS_DIR / "challenger_rf.joblib")
        xgb = joblib.load(config.MODELS_DIR / "challenger_xgb.joblib")
    except Exception:
        rf = xgb = None
    return {"primary": primary, "secondary": secondary, "rf": rf, "xgb": xgb}


# ---------------------------------------------------------------------------
# Tables (cached data)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_table(table: str) -> pd.DataFrame:
    df = pd.read_sql_query(f"SELECT * FROM {table}", get_db())
    for c in df.columns:
        if "date" in c:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_snapshots() -> pd.DataFrame:
    return load_table("monthly_snapshots")


@st.cache_data(show_spinner=False)
def load_borrowers() -> pd.DataFrame:
    return load_table("borrowers")


@st.cache_data(show_spinner=False)
def load_loans() -> pd.DataFrame:
    return load_table("loans")


@st.cache_data(show_spinner=False)
def load_payments() -> pd.DataFrame:
    return load_table("payment_history")


@st.cache_data(show_spinner=False)
def load_collections() -> pd.DataFrame:
    return load_table("collections_log")


@st.cache_data(show_spinner=False)
def load_features() -> pd.DataFrame:
    path = config.DATA_PROCESSED_DIR / "features.csv"
    if not path.exists():
        from src.feature_engineering.build_features import build_features

        df = build_features(get_db())
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)
        return df
    df = pd.read_csv(path)
    df["snapshot_date"] = pd.to_datetime(df["snapshot_date"])
    return df


@st.cache_data(show_spinner=False)
def load_queue() -> pd.DataFrame:
    path = config.REPORTS_DIR / "collection_queue.csv"
    if not path.exists():
        from src.collections.prioritization import build_collection_queue
        q = build_collection_queue(get_db(), load_features())
        q.to_csv(path, index=False)
    df = pd.read_csv(path)
    return df


@st.cache_data(show_spinner=False)
def load_metrics() -> dict:
    path = config.REPORTS_DIR / "model_metrics.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_shap_importance() -> dict:
    out = {}
    for name, key in [("scorecard", "shap_scorecard_importance.csv"),
                      ("xgb", "shap_xgb_importance.csv")]:
        p = config.REPORTS_DIR / key
        if p.exists():
            out[name] = pd.read_csv(p)
    return out


@st.cache_data(show_spinner=False)
def load_psi() -> pd.DataFrame:
    p = config.REPORTS_DIR / "psi_over_time.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_test_predictions() -> pd.DataFrame:
    p = config.REPORTS_DIR / "model_predictions_test.csv"
    if not p.exists():
        return pd.DataFrame()
    df = pd.read_csv(p)
    df["snapshot_date"] = pd.to_datetime(df["snapshot_date"])
    return df


@st.cache_data(show_spinner=False)
def load_iv_table() -> pd.DataFrame:
    p = config.REPORTS_DIR / "woe_iv_analysis.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_coefficients() -> pd.DataFrame:
    p = config.REPORTS_DIR / "scorecard_coefficients.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def latest_snapshot_date() -> str:
    return str(load_snapshots()["snapshot_date"].max().date())


def sql_result(name: str) -> pd.DataFrame:
    p = config.REPORTS_DIR / "sql_analysis" / f"{name}.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()
