"""Pytest fixtures: hand-crafted in-memory DB and helpers."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import config


@pytest.fixture()
def small_db() -> sqlite3.Connection:
    """A hand-crafted in-memory DB for financial-metric tests."""
    conn = sqlite3.connect(":memory:")

    snaps = pd.DataFrame([
        # one snapshot date; 4 loans with known DPD / outstanding
        {"loan_id": "L1", "borrower_id": "B1", "snapshot_date": "2024-01-31",
         "principal_outstanding": 100.0, "interest_outstanding": 0.0, "total_outstanding": 100.0,
         "dpd": 0, "dpd_bucket": "B0", "account_status": "Current"},
        {"loan_id": "L2", "borrower_id": "B2", "snapshot_date": "2024-01-31",
         "principal_outstanding": 200.0, "interest_outstanding": 10.0, "total_outstanding": 210.0,
         "dpd": 45, "dpd_bucket": "B2", "account_status": "Overdue"},
        {"loan_id": "L3", "borrower_id": "B3", "snapshot_date": "2024-01-31",
         "principal_outstanding": 300.0, "interest_outstanding": 20.0, "total_outstanding": 320.0,
         "dpd": 100, "dpd_bucket": "B4", "account_status": "NPA"},
        {"loan_id": "L4", "borrower_id": "B4", "snapshot_date": "2024-01-31",
         "principal_outstanding": 400.0, "interest_outstanding": 0.0, "total_outstanding": 400.0,
         "dpd": 20, "dpd_bucket": "B1", "account_status": "Overdue"},
        # a second month for roll-rate tests
        {"loan_id": "L1", "borrower_id": "B1", "snapshot_date": "2024-02-29",
         "principal_outstanding": 90.0, "interest_outstanding": 0.0, "total_outstanding": 90.0,
         "dpd": 0, "dpd_bucket": "B0", "account_status": "Current"},
        {"loan_id": "L2", "borrower_id": "B2", "snapshot_date": "2024-02-29",
         "principal_outstanding": 200.0, "interest_outstanding": 15.0, "total_outstanding": 215.0,
         "dpd": 75, "dpd_bucket": "B3", "account_status": "Overdue"},
        {"loan_id": "L3", "borrower_id": "B3", "snapshot_date": "2024-02-29",
         "principal_outstanding": 300.0, "interest_outstanding": 25.0, "total_outstanding": 325.0,
         "dpd": 130, "dpd_bucket": "B4", "account_status": "NPA"},
        {"loan_id": "L4", "borrower_id": "B4", "snapshot_date": "2024-02-29",
         "principal_outstanding": 390.0, "interest_outstanding": 0.0, "total_outstanding": 390.0,
         "dpd": 0, "dpd_bucket": "B0", "account_status": "Current"},
    ])
    snaps.to_sql("monthly_snapshots", conn, index=False, if_exists="replace")

    borrowers = pd.DataFrame([
        {"borrower_id": f"B{i}", "industry_sector": "Retail Trade", "state": "Maharashtra"}
        for i in range(1, 5)
    ])
    borrowers.to_sql("borrowers", conn, index=False, if_exists="replace")

    pays = pd.DataFrame([
        {"loan_id": "L1", "due_date": "2024-01-10", "payment_date": "2024-01-10",
         "due_amount": 50.0, "amount_paid": 50.0, "payment_delay_days": 0},
        {"loan_id": "L2", "due_date": "2024-01-10", "payment_date": "2024-01-20",
         "due_amount": 50.0, "amount_paid": 50.0, "payment_delay_days": 10},
        {"loan_id": "L1", "due_date": "2024-02-10", "payment_date": "2024-02-10",
         "due_amount": 50.0, "amount_paid": 50.0, "payment_delay_days": 0},
        {"loan_id": "L4", "due_date": "2024-02-10", "payment_date": "2024-02-12",
         "due_amount": 50.0, "amount_paid": 50.0, "payment_delay_days": 2},
    ])
    pays.to_sql("payment_history", conn, index=False, if_exists="replace")

    coll = pd.DataFrame([
        {"interaction_id": "C1", "loan_id": "L2", "interaction_date": "2024-01-15",
         "interaction_outcome": "Contacted - Promise to Pay", "contact_success": 1,
         "promise_fulfilled": 0, "promise_to_pay_date": "2024-01-25"},
        {"interaction_id": "C2", "loan_id": "L3", "interaction_date": "2024-01-16",
         "interaction_outcome": "Contacted - No Promise", "contact_success": 1,
         "promise_fulfilled": None, "promise_to_pay_date": None},
        {"interaction_id": "C3", "loan_id": "L2", "interaction_date": "2024-01-20",
         "interaction_outcome": "Not Contacted", "contact_success": 0,
         "promise_fulfilled": None, "promise_to_pay_date": None},
        {"interaction_id": "C4", "loan_id": "L4", "interaction_date": "2024-01-22",
         "interaction_outcome": "Contacted - Promise to Pay", "contact_success": 1,
         "promise_fulfilled": 0, "promise_to_pay_date": "2024-01-30"},
    ])
    coll.to_sql("collections_log", conn, index=False, if_exists="replace")

    return conn


@pytest.fixture(scope="session")
def real_db():
    """The full project database, if it has been built."""
    path = config.DB_PATH
    if not path.exists():
        pytest.skip("Full database not built — run `python run.py setup` first.")
    conn = sqlite3.connect(path)
    yield conn
    conn.close()


def has_models() -> bool:
    return (config.MODELS_DIR / "primary_scorecard.joblib").exists()
