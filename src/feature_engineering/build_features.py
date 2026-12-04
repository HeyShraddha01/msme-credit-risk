"""Feature engineering — point-in-time, leakage-safe.

Every feature is computed from information available ON OR BEFORE the snapshot
date. Future payments, future collection outcomes and future DPD are never used.
Payment-behaviour features are materialised point-in-time inside the repayment
engine (monthly_snapshots) so that a payment made *after* the snapshot can never
influence the feature. IDs and future-dated columns are excluded from the model
feature set (see FEATURE_COLUMNS).
"""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

from src import config

# ---------------------------------------------------------------------------
# Feature set definitions
# ---------------------------------------------------------------------------
STATIC_FEATURES = [
    "business_vintage_years",
    "sanctioned_amount",
    "disbursed_amount",
    "interest_rate",
    "tenure_months",
    "emi_amount",
    "secured_flag",          # 1 = Secured, 0 = Unsecured
]

CATEGORICAL_FEATURES = [
    "industry_sector",
    "enterprise_category",
    "state",
]

SNAPSHOT_FEATURES = [
    "principal_outstanding",
    "total_outstanding",
    "utilization_ratio",
    "payment_to_due_ratio",
    "missed_emi_count_3m",
    "missed_emi_count_6m",
    # point-in-time payment behaviour (materialised in snapshots from the ledger)
    "days_since_last_payment",
    "payment_delay_mean_3m",
    "payment_delay_trend",
    "partial_payment_frequency_3m",
    "bounce_frequency_3m",
    "consecutive_missed_payments",
]

ECON_FEATURES = [
    "synthetic_cashflow_stress_index",
    "synthetic_cost_pressure_index",
    "synthetic_demand_index",
]

LAG_FEATURES = [
    "current_dpd",
    "previous_month_dpd",
    "dpd_change_3m",
    "maximum_dpd_6m",
    "number_of_bucket_transitions_6m",
    "previous_cure_frequency_6m",
]

TENURE_FEATURES = [
    "loan_vintage_months",
    "loan_tenure_remaining",
]

COLLECTIONS_FEATURES = [
    "contact_success_rate_3m",
    "previous_promise_to_pay_count",
    "broken_promise_count_3m",
    "days_since_last_successful_contact",
]

FEATURE_COLUMNS = (
    STATIC_FEATURES
    + SNAPSHOT_FEATURES
    + ECON_FEATURES
    + LAG_FEATURES
    + TENURE_FEATURES
    + COLLECTIONS_FEATURES
)

NUMERIC_FEATURES = [f for f in FEATURE_COLUMNS if f not in CATEGORICAL_FEATURES]

# Columns kept on the frame for cohorting / auditing but NEVER used as predictors.
ID_COLUMNS = ["loan_id", "borrower_id", "snapshot_date", "dpd_bucket"]


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def _load_table(conn: sqlite3.Connection, table: str) -> pd.DataFrame:
    return pd.read_sql_query(f"SELECT * FROM {table}", conn)


def load_base_frame(conn: sqlite3.Connection) -> pd.DataFrame:
    """Snapshots joined with static borrower/loan attributes and econ indicators."""
    snaps = _load_table(conn, "monthly_snapshots")
    borrowers = _load_table(conn, "borrowers")
    loans = _load_table(conn, "loans")
    econ = _load_table(conn, "economic_indicators")

    df = snaps.merge(loans.drop(columns=["borrower_id"]), on="loan_id", how="left")
    df = df.merge(borrowers[["borrower_id", "industry_sector", "enterprise_category",
                             "state", "business_vintage_years"]], on="borrower_id", how="left")

    for c in ("snapshot_date", "disbursement_date", "maturity_date"):
        df[c] = pd.to_datetime(df[c])

    # Contemporaneous economic indicators (same month-end, state, sector).
    econ["observation_date"] = pd.to_datetime(econ["observation_date"])
    df = df.merge(
        econ,
        left_on=["snapshot_date", "state", "industry_sector"],
        right_on=["observation_date", "state", "industry_sector"],
        how="left",
        suffixes=("", "_econ"),
    )

    df["secured_flag"] = (df["secured_status"] == "Secured").astype(int)
    df = df.sort_values(["loan_id", "snapshot_date"]).reset_index(drop=True)
    return df


# ---------------------------------------------------------------------------
# Lag / tenure features (vectorized per loan)
# ---------------------------------------------------------------------------
def add_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    g = df.groupby("loan_id", sort=False)

    df["current_dpd"] = df["dpd"]
    df["previous_month_dpd"] = g["dpd"].shift(1).fillna(0)
    df["dpd_change_3m"] = df["dpd"] - g["dpd"].shift(3).fillna(0)
    df["maximum_dpd_6m"] = (
        g["dpd"].rolling(6, min_periods=1).max().reset_index(level=0, drop=True)
    )

    bucket_rank = {"B0": 0, "B1": 1, "B2": 2, "B3": 3, "B4": 4}
    df["_brank"] = df["dpd_bucket"].map(bucket_rank).astype(float)
    prev = g["_brank"].shift(1)
    df["changed"] = (df["_brank"].ne(prev)).astype(int)
    df["cured"] = ((df["_brank"] == 0) & (prev > 0)).astype(int)

    df["number_of_bucket_transitions_6m"] = (
        g["changed"].rolling(6, min_periods=1).sum().reset_index(level=0, drop=True)
    )
    df["previous_cure_frequency_6m"] = (
        g["cured"].rolling(6, min_periods=1).sum().reset_index(level=0, drop=True)
    )
    df = df.drop(columns=["_brank", "changed", "cured"])

    df["loan_vintage_months"] = (
        (df["snapshot_date"].dt.to_period("M") - df["disbursement_date"].dt.to_period("M"))
        .apply(lambda x: x.n)
    )
    df["loan_tenure_remaining"] = np.clip(df["tenure_months"] - df["loan_vintage_months"], 0, None)
    return df


# ---------------------------------------------------------------------------
# Collections features (per loan, point-in-time)
# ---------------------------------------------------------------------------
def _collections_features_for_loan(
    coll: pd.DataFrame, snap_dates: pd.DatetimeIndex
) -> pd.DataFrame:
    coll = coll.sort_values("interaction_date").reset_index(drop=True)
    i_date = coll["interaction_date"]
    i_m = (i_date.dt.year * 12 + i_date.dt.month).to_numpy()
    snap_m = (snap_dates.year * 12 + snap_dates.month).to_numpy()
    success = coll["contact_success"].to_numpy()
    ptp = (coll["interaction_outcome"] == "Contacted - Promise to Pay").to_numpy()
    # A promise counts as "broken" only once its promise date has passed by the
    # snapshot (otherwise the outcome is not yet known at observation time).
    ptp_date = pd.to_datetime(coll["promise_to_pay_date"])
    fulfilled = coll["promise_fulfilled"].to_numpy()
    broken = (ptp & (fulfilled == 0))

    cs_succ = np.cumsum(success.astype(float))
    cs_ptp = np.cumsum(ptp.astype(float))

    snap_ns = np.asarray(snap_dates, dtype="datetime64[ns]").astype("int64")
    i_date_ns = i_date.astype("int64").to_numpy()
    ptp_date_ns = ptp_date.astype("int64").to_numpy()
    DAY_NS = 86_400_000_000_000

    rows = []
    for j, sm in enumerate(snap_m):
        snap = snap_dates[j]
        i3l = int(np.searchsorted(i_m, sm - 3, side="right"))
        i3u = int(np.searchsorted(i_m, sm, side="right"))
        n3 = i3u - i3l
        if n3 > 0:
            contact_rate = (cs_succ[i3u - 1] - (cs_succ[i3l - 1] if i3l else 0)) / n3
            # broken promises in the 3-month window whose promise date has passed
            seg = broken[i3l:i3u] & (ptp_date_ns[i3l:i3u] <= snap_ns[j])
            broken_3m = int(seg.sum())
        else:
            contact_rate = 0.0
            broken_3m = 0

        i_all = int(np.searchsorted(i_m, sm, side="right"))
        ptp_count = int(cs_ptp[i_all - 1]) if i_all else 0

        succ_dates_ns = i_date_ns[(success == 1) & (i_date_ns <= snap_ns[j])]
        dslsc = int((snap_ns[j] - succ_dates_ns.max()) / DAY_NS) if len(succ_dates_ns) else 9999

        rows.append({
            "snapshot_date": snap,
            "contact_success_rate_3m": round(float(contact_rate), 4),
            "previous_promise_to_pay_count": ptp_count,
            "broken_promise_count_3m": broken_3m,
            "days_since_last_successful_contact": dslsc,
        })
    return pd.DataFrame(rows)


def add_collections_features(df: pd.DataFrame, conn: sqlite3.Connection) -> pd.DataFrame:
    coll = _load_table(conn, "collections_log")
    coll["interaction_date"] = pd.to_datetime(coll["interaction_date"])

    pieces = []
    for lid, grp in df.groupby("loan_id", sort=False):
        lc = coll[coll["loan_id"] == lid]
        snap_dates = pd.DatetimeIndex(grp["snapshot_date"].to_numpy())
        f = _collections_features_for_loan(lc, snap_dates)
        f["loan_id"] = lid
        pieces.append(f)
    feats = pd.concat(pieces, ignore_index=True)
    feats["snapshot_date"] = pd.to_datetime(feats["snapshot_date"])
    df = df.merge(feats, on=["loan_id", "snapshot_date"], how="left")
    return df


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def build_features(conn: sqlite3.Connection) -> pd.DataFrame:
    """Build the full point-in-time feature frame."""
    df = load_base_frame(conn)
    df = add_lag_features(df)
    df = add_collections_features(df, conn)

    for c in COLLECTIONS_FEATURES:
        df[c] = df[c].fillna(0)
    df["days_since_last_successful_contact"] = df["days_since_last_successful_contact"].clip(0, 9999)

    return df


def save_features(df: pd.DataFrame) -> str:
    path = config.DATA_PROCESSED_DIR / "features.csv"
    df.to_csv(path, index=False)
    return str(path)


if __name__ == "__main__":
    from src.database.schema import connect
    conn = connect()
    df = build_features(conn)
    print("features:", len(df), "rows,", len(FEATURE_COLUMNS), "feature columns")
    print("saved:", save_features(df))
    conn.close()
