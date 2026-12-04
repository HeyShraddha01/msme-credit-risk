"""Run all SQL analytical queries and save results to reports/.

Produces reports/sql_analysis/ with one CSV per query plus a consolidated
Markdown EDA summary.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src import config
from src.database.schema import connect

QUERY_LABELS = {
    "01_portfolio_exposure": "Portfolio exposure",
    "02_dpd_bucket_distribution": "DPD bucket distribution",
    "03_monthly_delinquency_trends": "Monthly PAR trends",
    "04_b0_to_b1_roll_rate": "B0->B1 roll rate",
    "05_b1_to_b2_roll_rate": "B1->B2 roll rate",
    "06_cure_rates": "Cure rate",
    "07_sector_delinquency": "Sector delinquency",
    "08_state_exposure": "State exposure",
    "09_collection_efficiency": "Collection efficiency",
    "10_ptp_performance": "Promise-to-pay performance",
    "11_vintage_cohort": "Vintage cohort",
}


def run_all_sql(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    """Execute every sql/*.sql file and return {query_name: DataFrame}."""
    results = {}
    for path in sorted(config.SQL_DIR.glob("*.sql")):
        name = path.stem
        sql = path.read_text(encoding="utf-8")
        results[name] = pd.read_sql_query(sql, conn)
    return results


def save_sql_analysis(conn: sqlite3.Connection) -> str:
    """Save each query result as CSV and write an EDA markdown summary."""
    out_dir = config.REPORTS_DIR / "sql_analysis"
    out_dir.mkdir(parents=True, exist_ok=True)

    results = run_all_sql(conn)
    lines = ["# SQL Analysis & Exploratory Summary", ""]

    for name, df in results.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
        label = QUERY_LABELS.get(name, name)
        lines.append(f"## {name} — {label}")
        lines.append("")
        lines.append(df.head(12).to_markdown(index=False))
        lines.append("")

    (config.REPORTS_DIR / "sql_analysis_summary.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    return str(out_dir)


if __name__ == "__main__":
    conn = connect()
    print(save_sql_analysis(conn))
    conn.close()
