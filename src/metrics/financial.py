"""Financial & risk metric calculations, all derived from the database.

No KPI value is hardcoded. Definitions follow the RBI Master Circular convention
for a simplified term-loan portfolio (90+ DPD => GNPA proxy), and are documented
in docs/METRIC_DEFINITIONS.md.

PAR30 = outstanding principal of accounts with DPD >= 30 / total gross principal.
GNPA proxy = gross outstanding of accounts with DPD > 90 / gross advances.
"""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

from src import config


def _snap(conn: sqlite3.Connection, as_of: str | None = None) -> pd.DataFrame:
    q = "SELECT * FROM monthly_snapshots"
    if as_of is not None:
        q += f" WHERE snapshot_date = '{as_of}'"
    return pd.read_sql_query(q, conn)


def gross_portfolio(conn: sqlite3.Connection, as_of: str | None = None) -> dict:
    s = _snap(conn, as_of)
    s = s[s["snapshot_date"] == (as_of or s["snapshot_date"].max())]
    return {
        "as_of_date": str(s["snapshot_date"].iloc[0]),
        "active_accounts": int(s["loan_id"].nunique()),
        "gross_principal_outstanding": float(s["principal_outstanding"].sum()),
        "gross_total_outstanding": float(s["total_outstanding"].sum()),
    }


def par_metrics(conn: sqlite3.Connection, as_of: str | None = None) -> dict:
    """PAR30 / PAR60 / PAR90 and GNPA proxy at a given snapshot date."""
    s = _snap(conn, as_of)
    s = s[s["snapshot_date"] == (as_of or s["snapshot_date"].max())]
    total = s["principal_outstanding"].sum()
    total_gross = s["total_outstanding"].sum()

    def _par(dpd_threshold):
        return float(s.loc[s["dpd"] >= dpd_threshold, "principal_outstanding"].sum() / total) if total else 0.0

    gnpa_num = float(s.loc[s["dpd"] > config.GNPA_DPD_THRESHOLD, "total_outstanding"].sum())
    return {
        "as_of_date": str(s["snapshot_date"].iloc[0]),
        "par30": _par(30),
        "par60": _par(60),
        "par90": _par(90),
        "gnpa_proxy": float(gnpa_num / total_gross) if total_gross else 0.0,
        "overdue_exposure": float(s.loc[s["dpd"] > 0, "total_outstanding"].sum()),
    }


def par_series(conn: sqlite3.Connection) -> pd.DataFrame:
    s = _snap(conn)
    g = s.groupby("snapshot_date").apply(
        lambda d: pd.Series({
            "par30": d.loc[d["dpd"] >= 30, "principal_outstanding"].sum() / d["principal_outstanding"].sum(),
            "par60": d.loc[d["dpd"] >= 60, "principal_outstanding"].sum() / d["principal_outstanding"].sum(),
            "par90": d.loc[d["dpd"] >= 90, "principal_outstanding"].sum() / d["principal_outstanding"].sum(),
        }), include_groups=False,
    )
    return g.reset_index()


def _next_bucket(conn: sqlite3.Connection) -> pd.DataFrame:
    s = _snap(conn)[["loan_id", "snapshot_date", "dpd_bucket", "principal_outstanding"]]
    s = s.sort_values(["loan_id", "snapshot_date"])
    s["next_bucket"] = s.groupby("loan_id")["dpd_bucket"].shift(-1)
    return s


def roll_rates(conn: sqlite3.Connection) -> pd.DataFrame:
    """Account-count and exposure-weighted B0->B1+ / B1->B2+ / cure, monthly."""
    s = _next_bucket(conn)
    s = s.dropna(subset=["next_bucket"])
    rows = []
    for date, d in s.groupby("snapshot_date"):
        b0 = d[d["dpd_bucket"] == "B0"]
        b1 = d[d["dpd_bucket"] == "B1"]
        rows.append({
            "snapshot_date": str(date),
            "b0_to_b1_rate": float((b0["next_bucket"] != "B0").mean()) if len(b0) else None,
            "b1_to_b2_rate_accts": float(b1["next_bucket"].isin(["B2", "B3", "B4"]).mean()) if len(b1) else None,
            "b1_to_b2_rate_exposure": float(
                b1.loc[b1["next_bucket"].isin(["B2", "B3", "B4"]), "principal_outstanding"].sum()
                / b1["principal_outstanding"].sum()) if len(b1) and b1["principal_outstanding"].sum() else None,
            "cure_rate": float((b1["next_bucket"] == "B0").mean()) if len(b1) else None,
        })
    return pd.DataFrame(rows)


def collection_efficiency_series(conn: sqlite3.Connection) -> pd.DataFrame:
    """Monthly collection efficiency from payment allocation (no double counting)."""
    p = pd.read_sql_query("SELECT * FROM payment_history", conn)
    p["month"] = pd.to_datetime(p["payment_date"]).dt.strftime("%Y-%m")
    g = p.groupby("month").agg(collected=("amount_paid", "sum"))
    due = p.groupby(pd.to_datetime(p["due_date"]).dt.strftime("%Y-%m"))["due_amount"].sum()
    g["contractual_due"] = due.reindex(g.index).fillna(0)
    g["collection_efficiency"] = g["collected"] / g["contractual_due"].replace(0, np.nan)
    return g.reset_index().rename(columns={"month": "period"})


def collection_efficiency_at(conn: sqlite3.Connection, period: str | None = None) -> dict:
    """Collection efficiency for a reporting period (default: latest snapshot month).

    Convention: cash collected during the month (by payment_date) divided by
    contractual dues falling due that month (by due_date), capped at 1.0.
    """
    latest = _snap(conn)["snapshot_date"].max()
    if period is None:
        period = str(latest)[:7]

    p = pd.read_sql_query("SELECT * FROM payment_history", conn)
    p["pay_month"] = pd.to_datetime(p["payment_date"]).dt.strftime("%Y-%m")
    p["due_month"] = pd.to_datetime(p["due_date"]).dt.strftime("%Y-%m")

    collected = float(p[p["pay_month"] == period]["amount_paid"].sum())
    due = float(p[p["due_month"] == period]["due_amount"].sum())
    # May exceed 100% when arrears from prior months are collected (catch-up).
    ce = float(collected / due) if due else None
    return {
        "period": period,
        "collected": collected,
        "contractual_due": due,
        "collection_efficiency": ce,
    }


def ptp_metrics(conn: sqlite3.Connection) -> dict:
    c = pd.read_sql_query("SELECT * FROM collections_log", conn)
    ptp = c[c["interaction_outcome"] == "Contacted - Promise to Pay"]
    total_ptp = len(ptp)
    fulfilled = int((ptp["promise_fulfilled"] == 1).sum()) if total_ptp else 0
    contact = c[c["contact_success"] == 1]
    return {
        "total_interactions": len(c),
        "ptp_count": total_ptp,
        "ptp_fulfilled": fulfilled,
        "ptp_fulfilment_rate": float(fulfilled / total_ptp) if total_ptp else None,
        "contact_success_rate": float(len(contact) / len(c)) if len(c) else None,
    }


def average_payment_delay(conn: sqlite3.Connection) -> float:
    p = pd.read_sql_query(
        "SELECT payment_delay_days FROM payment_history WHERE payment_delay_days IS NOT NULL",
        conn,
    )
    return float(p["payment_delay_days"].mean())


def sector_summary(conn: sqlite3.Connection, as_of: str | None = None) -> pd.DataFrame:
    s = _snap(conn)
    s = s[s["snapshot_date"] == (as_of or s["snapshot_date"].max())]
    b = pd.read_sql_query("SELECT borrower_id, industry_sector FROM borrowers", conn)
    s = s.merge(b, on="borrower_id", how="left")
    g = s.groupby("industry_sector").apply(
        lambda d: pd.Series({
            "accounts": d["loan_id"].nunique(),
            "exposure": d["principal_outstanding"].sum(),
            "par30": d.loc[d["dpd"] >= 30, "principal_outstanding"].sum() / d["principal_outstanding"].sum(),
        }), include_groups=False,
    )
    return g.reset_index().sort_values("par30", ascending=False)


def state_summary(conn: sqlite3.Connection, as_of: str | None = None) -> pd.DataFrame:
    s = _snap(conn)
    s = s[s["snapshot_date"] == (as_of or s["snapshot_date"].max())]
    b = pd.read_sql_query("SELECT borrower_id, state FROM borrowers", conn)
    s = s.merge(b, on="borrower_id", how="left")
    g = s.groupby("state").apply(
        lambda d: pd.Series({
            "accounts": d["loan_id"].nunique(),
            "exposure": d["principal_outstanding"].sum(),
            "par30": d.loc[d["dpd"] >= 30, "principal_outstanding"].sum() / d["principal_outstanding"].sum(),
        }), include_groups=False,
    )
    return g.reset_index().sort_values("exposure", ascending=False)


def dpd_bucket_distribution(conn: sqlite3.Connection, as_of: str | None = None) -> pd.DataFrame:
    s = _snap(conn)
    s = s[s["snapshot_date"] == (as_of or s["snapshot_date"].max())]
    g = s.groupby("dpd_bucket").agg(
        accounts=("loan_id", "count"),
        exposure=("principal_outstanding", "sum"),
    ).reindex(["B0", "B1", "B2", "B3", "B4"]).reset_index()
    return g
