"""SQLite schema definition.

Relational schema with primary keys, foreign keys and indexes. Dates are stored
as ISO 'YYYY-MM-DD' text for SQLite portability.
"""
from __future__ import annotations

import sqlite3

from src import config

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS borrowers (
    borrower_id           TEXT PRIMARY KEY,
    business_name         TEXT NOT NULL,
    business_type         TEXT NOT NULL,
    industry_sector       TEXT NOT NULL,
    state                 TEXT NOT NULL,
    district              TEXT NOT NULL,
    business_vintage_years INTEGER NOT NULL,
    enterprise_category   TEXT NOT NULL,
    registration_type     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS loans (
    loan_id           TEXT PRIMARY KEY,
    borrower_id       TEXT NOT NULL REFERENCES borrowers(borrower_id),
    loan_product      TEXT NOT NULL,
    sanctioned_amount REAL NOT NULL,
    disbursed_amount  REAL NOT NULL,
    interest_rate     REAL NOT NULL,
    tenure_months     INTEGER NOT NULL,
    emi_amount        REAL NOT NULL,
    disbursement_date TEXT NOT NULL,
    maturity_date     TEXT NOT NULL,
    secured_status    TEXT NOT NULL,
    repayment_frequency TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS monthly_snapshots (
    loan_id                TEXT NOT NULL REFERENCES loans(loan_id),
    borrower_id            TEXT NOT NULL REFERENCES borrowers(borrower_id),
    snapshot_date          TEXT NOT NULL,
    principal_outstanding  REAL NOT NULL,
    interest_outstanding   REAL NOT NULL,
    total_outstanding      REAL NOT NULL,
    emi_due                REAL NOT NULL,
    dpd                    INTEGER NOT NULL,
    dpd_bucket             TEXT NOT NULL,
    account_status         TEXT NOT NULL,
    utilization_ratio      REAL NOT NULL,
    payment_to_due_ratio   REAL NOT NULL,
    missed_emi_count_3m    INTEGER NOT NULL,
    missed_emi_count_6m    INTEGER NOT NULL,
    days_since_last_payment     INTEGER NOT NULL,
    payment_delay_mean_3m       REAL NOT NULL,
    payment_delay_trend         REAL NOT NULL,
    partial_payment_frequency_3m REAL NOT NULL,
    bounce_frequency_3m         REAL NOT NULL,
    consecutive_missed_payments INTEGER NOT NULL,
    PRIMARY KEY (loan_id, snapshot_date)
);

CREATE TABLE IF NOT EXISTS payment_history (
    payment_id                TEXT PRIMARY KEY,
    loan_id                   TEXT NOT NULL REFERENCES loans(loan_id),
    due_date                  TEXT NOT NULL,
    payment_date              TEXT,
    due_amount                REAL NOT NULL,
    amount_paid               REAL NOT NULL,
    payment_status            TEXT NOT NULL,
    payment_delay_days        INTEGER,
    bounce_indicator          INTEGER NOT NULL,
    partial_payment_indicator INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS collections_log (
    interaction_id       TEXT PRIMARY KEY,
    loan_id              TEXT NOT NULL REFERENCES loans(loan_id),
    interaction_date     TEXT NOT NULL,
    interaction_channel  TEXT NOT NULL,
    interaction_outcome  TEXT NOT NULL,
    promise_to_pay_date  TEXT,
    promise_to_pay_amount REAL,
    promise_fulfilled    INTEGER,
    contact_success      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS economic_indicators (
    observation_date            TEXT NOT NULL,
    state                       TEXT NOT NULL,
    industry_sector             TEXT NOT NULL,
    synthetic_demand_index      REAL NOT NULL,
    synthetic_cost_pressure_index REAL NOT NULL,
    synthetic_cashflow_stress_index REAL NOT NULL,
    PRIMARY KEY (observation_date, state, industry_sector)
);

CREATE INDEX IF NOT EXISTS idx_snap_loan      ON monthly_snapshots(loan_id);
CREATE INDEX IF NOT EXISTS idx_snap_borrower  ON monthly_snapshots(borrower_id);
CREATE INDEX IF NOT EXISTS idx_snap_date      ON monthly_snapshots(snapshot_date);
CREATE INDEX IF NOT EXISTS idx_snap_bucket    ON monthly_snapshots(dpd_bucket);
CREATE INDEX IF NOT EXISTS idx_pay_loan       ON payment_history(loan_id);
CREATE INDEX IF NOT EXISTS idx_pay_due        ON payment_history(due_date);
CREATE INDEX IF NOT EXISTS idx_coll_loan      ON collections_log(loan_id);
CREATE INDEX IF NOT EXISTS idx_coll_date      ON collections_log(interaction_date);
CREATE INDEX IF NOT EXISTS idx_loan_borrower  ON loans(borrower_id);
"""


def connect(db_path: str | None = None) -> sqlite3.Connection:
    """Open a connection to the SQLite database (creating parent dir if needed)."""
    path = db_path or str(config.DB_PATH)
    if db_path is None:
        config.DATA_DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables and indexes (dropping any existing ones first)."""
    for t in ("monthly_snapshots", "payment_history", "collections_log",
              "loans", "borrowers", "economic_indicators"):
        conn.execute(f"DROP TABLE IF EXISTS {t}")
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def initialize_database(db_path: str | None = None) -> sqlite3.Connection:
    """Create the schema and return a connection."""
    conn = connect(db_path)
    create_schema(conn)
    return conn
