"""Dataset integrity and exploratory quality checks.

Produces a structured report (dict) plus a Markdown summary used by the
Data & Methodology page and by the test suite.
"""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd

from src import config


def _q(query: str, conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(query, conn)


def run_checks(conn: sqlite3.Connection) -> dict:
    """Run the full data-quality battery. Returns a report dict."""
    report: dict = {}

    # --- row counts -----------------------------------------------------------
    report["row_counts"] = {
        t: int(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
        for t in ("borrowers", "loans", "monthly_snapshots", "payment_history",
                  "collections_log", "economic_indicators")
    }

    # --- primary key uniqueness ----------------------------------------------
    pk_checks = {
        "borrowers": "borrower_id",
        "loans": "loan_id",
        "payment_history": "payment_id",
        "collections_log": "interaction_id",
        "monthly_snapshots": "loan_id, snapshot_date",
        "economic_indicators": "observation_date, state, industry_sector",
    }
    report["pk_uniqueness"] = {}
    for table, pk in pk_checks.items():
        dup = int(_q(
            f"SELECT COUNT(*) FROM (SELECT {pk} FROM {table} GROUP BY {pk} "
            f"HAVING COUNT(*) > 1)", conn).iloc[0, 0])
        report["pk_uniqueness"][table] = dup

    # --- foreign key integrity ------------------------------------------------
    report["fk_integrity"] = {
        "loans->borrowers": int(_q(
            "SELECT COUNT(*) FROM loans l LEFT JOIN borrowers b "
            "ON l.borrower_id = b.borrower_id WHERE b.borrower_id IS NULL",
            conn).iloc[0, 0]),
        "snapshots->loans": int(_q(
            "SELECT COUNT(*) FROM monthly_snapshots s LEFT JOIN loans l "
            "ON s.loan_id = l.loan_id WHERE l.loan_id IS NULL", conn).iloc[0, 0]),
        "payments->loans": int(_q(
            "SELECT COUNT(*) FROM payment_history p LEFT JOIN loans l "
            "ON p.loan_id = l.loan_id WHERE l.loan_id IS NULL", conn).iloc[0, 0]),
        "collections->loans": int(_q(
            "SELECT COUNT(*) FROM collections_log c LEFT JOIN loans l "
            "ON c.loan_id = l.loan_id WHERE l.loan_id IS NULL", conn).iloc[0, 0]),
    }

    # --- missing values -------------------------------------------------------
    missing = {}
    for table in ("borrowers", "loans", "monthly_snapshots", "payment_history"):
        df = _q(f"SELECT * FROM {table}", conn)
        n_missing = int(df.isna().sum().sum())
        missing[table] = n_missing
    # payment_date is legitimately NULL for missed payments; count separately.
    report["missing_values"] = missing
    report["null_payment_dates"] = int(_q(
        "SELECT COUNT(*) FROM payment_history WHERE payment_date IS NULL",
        conn).iloc[0, 0])

    # --- value-range validity -------------------------------------------------
    report["invalid_dpd"] = int(_q(
        "SELECT COUNT(*) FROM monthly_snapshots WHERE dpd < 0", conn).iloc[0, 0])
    report["invalid_status"] = int(_q(
        "SELECT COUNT(*) FROM monthly_snapshots "
        "WHERE account_status NOT IN ('Current','Overdue','NPA')", conn).iloc[0, 0])
    report["negative_outstanding"] = int(_q(
        "SELECT COUNT(*) FROM monthly_snapshots WHERE total_outstanding < -0.01",
        conn).iloc[0, 0])
    report["invalid_buckets"] = int(_q(
        "SELECT COUNT(*) FROM monthly_snapshots "
        "WHERE dpd_bucket NOT IN ('B0','B1','B2','B3','B4')", conn).iloc[0, 0])

    # --- delinquency distribution ---------------------------------------------
    report["bucket_distribution"] = _q(
        "SELECT dpd_bucket, COUNT(*) AS n FROM monthly_snapshots "
        "GROUP BY dpd_bucket ORDER BY dpd_bucket", conn).to_dict("records")

    # --- class imbalance (roll targets) ---------------------------------------
    # (computed against the feature table later; here a coarse proxy from snapshots)
    report["snapshot_months"] = _q(
        "SELECT MIN(snapshot_date) AS first, MAX(snapshot_date) AS last "
        "FROM monthly_snapshots", conn).to_dict("records")[0]

    # --- payment status mix ---------------------------------------------------
    report["payment_status_mix"] = _q(
        "SELECT payment_status, COUNT(*) AS n FROM payment_history "
        "GROUP BY payment_status ORDER BY payment_status", conn).to_dict("records")

    # --- payment delay distribution -------------------------------------------
    report["payment_delay_quantiles"] = _q(
        "SELECT MIN(payment_delay_days) AS min, AVG(payment_delay_days) AS mean, "
        "MAX(payment_delay_days) AS max FROM payment_history "
        "WHERE payment_delay_days IS NOT NULL", conn).to_dict("records")[0]

    # --- outstanding balance summary (INR) ------------------------------------
    report["outstanding_summary"] = _q(
        "SELECT MIN(total_outstanding) AS min, AVG(total_outstanding) AS mean, "
        "MAX(total_outstanding) AS max FROM monthly_snapshots", conn).to_dict("records")[0]

    # --- sanctioned amount summary --------------------------------------------
    report["sanctioned_summary"] = _q(
        "SELECT MIN(sanctioned_amount) AS min, AVG(sanctioned_amount) AS mean, "
        "MAX(sanctioned_amount) AS max FROM loans", conn).to_dict("records")[0]

    return report


def write_quality_report(conn: sqlite3.Connection) -> str:
    """Write the quality report to reports/data_quality_report.md and return path."""
    report = run_checks(conn)
    path = config.REPORTS_DIR / "data_quality_report.md"
    lines = ["# Data Quality Report", ""]

    lines += ["## Row counts", ""]
    for t, c in report["row_counts"].items():
        lines.append(f"- {t}: {c:,}")
    lines.append("")

    lines += ["## Primary key uniqueness (duplicate counts, expect 0)", ""]
    for t, d in report["pk_uniqueness"].items():
        lines.append(f"- {t}: {d}")
    lines.append("")

    lines += ["## Foreign key integrity (orphan counts, expect 0)", ""]
    for k, v in report["fk_integrity"].items():
        lines.append(f"- {k}: {v}")
    lines.append("")

    lines += ["## Missing values (cell count)", ""]
    for k, v in report["missing_values"].items():
        lines.append(f"- {k}: {v}")
    lines.append(f"- NULL payment_date rows (missed payments, legitimate): "
                 f"{report['null_payment_dates']:,}")
    lines.append("")

    lines += ["## Range validity (expect 0)", ""]
    for k in ("invalid_dpd", "invalid_status", "negative_outstanding", "invalid_buckets"):
        lines.append(f"- {k}: {report[k]}")
    lines.append("")

    lines += ["## DPD bucket distribution", ""]
    for r in report["bucket_distribution"]:
        lines.append(f"- {r['dpd_bucket']}: {r['n']:,}")
    lines.append("")

    lines += ["## Payment status mix", ""]
    for r in report["payment_status_mix"]:
        lines.append(f"- {r['payment_status']}: {r['n']:,}")
    lines.append("")

    lines += ["## Numeric summaries", ""]
    lines.append(f"- Payment delay days (paid): min={report['payment_delay_quantiles']['min']}, "
                 f"mean={report['payment_delay_quantiles']['mean']:.1f}, "
                 f"max={report['payment_delay_quantiles']['max']}")
    lines.append(f"- Total outstanding (INR): min={report['outstanding_summary']['min']:,.0f}, "
                 f"mean={report['outstanding_summary']['mean']:,.0f}, "
                 f"max={report['outstanding_summary']['max']:,.0f}")
    lines.append(f"- Sanctioned amount (INR): min={report['sanctioned_summary']['min']:,.0f}, "
                 f"mean={report['sanctioned_summary']['mean']:,.0f}, "
                 f"max={report['sanctioned_summary']['max']:,.0f}")
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    return str(path)


if __name__ == "__main__":
    from src.database.schema import connect
    conn = connect()
    print(write_quality_report(conn))
    conn.close()
