"""Load the generated CSVs into SQLite."""
from __future__ import annotations

import sqlite3

import pandas as pd

from src import config
from src.database import schema


# Table name -> (csv filename, list of date columns to normalise)
TABLES = {
    "borrowers": ("borrowers.csv", []),
    "loans": ("loans.csv", ["disbursement_date", "maturity_date"]),
    "monthly_snapshots": ("monthly_snapshots.csv", ["snapshot_date"]),
    "payment_history": ("payment_history.csv", ["due_date", "payment_date"]),
    "collections_log": ("collections_log.csv",
                        ["interaction_date", "promise_to_pay_date"]),
    "economic_indicators": ("economic_indicators.csv", ["observation_date"]),
}


def _normalise_dates(df: pd.DataFrame, date_cols: list[str]) -> pd.DataFrame:
    df = df.copy()
    for c in date_cols:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce").dt.strftime("%Y-%m-%d")
    return df


def load_csvs_to_sqlite(
    conn: sqlite3.Connection,
    data_dir=None,
    if_exists: str = "append",
) -> None:
    """Read every raw CSV and write it into the corresponding table.

    Uses ``append`` so the schema created by :func:`create_schema` (primary keys,
    foreign keys and indexes) is preserved.
    """
    data_dir = data_dir or config.DATA_RAW_DIR
    for table, (csv_name, date_cols) in TABLES.items():
        path = data_dir / csv_name
        if not path.exists():
            raise FileNotFoundError(f"Missing dataset: {path}")
        df = pd.read_csv(path)
        df = _normalise_dates(df, date_cols)
        df.to_sql(table, conn, if_exists=if_exists, index=False)
    conn.commit()


def build_database(db_path: str | None = None, data_dir=None) -> sqlite3.Connection:
    """Create schema and load all datasets. Returns an open connection."""
    conn = schema.initialize_database(db_path)
    load_csvs_to_sqlite(conn, data_dir=data_dir)
    return conn


if __name__ == "__main__":
    conn = build_database()
    n = {}
    for t in TABLES:
        n[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    for t, c in n.items():
        print(f"{t:22s} {c:>10,}")
    conn.close()
