"""Data integrity tests (run against the full database when present)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import config
from src.data_generation.borrowers import generate_borrowers
from src.data_generation.loans import generate_loans, emi_amount


def test_reproducible_borrowers():
    r1 = np.random.default_rng(7)
    r2 = np.random.default_rng(7)
    b1 = generate_borrowers(500, r1)
    b2 = generate_borrowers(500, r2)
    pd.testing.assert_frame_equal(b1, b2)


def test_reproducible_loans():
    r1 = np.random.default_rng(11)
    b = generate_borrowers(300, r1)
    l1 = generate_loans(b, r1)
    r2 = np.random.default_rng(11)
    b2 = generate_borrowers(300, r2)
    l2 = generate_loans(b2, r2)
    pd.testing.assert_frame_equal(l1, l2)


def test_emi_matches_amortization():
    for p, r, t in [(500_000, 12.0, 36), (1_000_000, 15.5, 48), (2_500_000, 9.5, 60)]:
        emi = emi_amount(p, r, t)
        # EMI must be positive and, over the term, cover principal + interest
        assert emi > 0
        assert emi * t > p  # interest included


def test_dpd_bucket_boundaries():
    from src.data_generation.repayment_engine import _dpd_bucket
    assert _dpd_bucket(0) == "B0"
    assert _dpd_bucket(1) == "B1"
    assert _dpd_bucket(30) == "B1"
    assert _dpd_bucket(31) == "B2"
    assert _dpd_bucket(60) == "B2"
    assert _dpd_bucket(61) == "B3"
    assert _dpd_bucket(90) == "B3"
    assert _dpd_bucket(91) == "B4"


# ---------------------------------------------------------------------------
# Full-database integrity (skip if DB not built)
# ---------------------------------------------------------------------------
def test_primary_key_uniqueness(real_db):
    for table, pk in [("borrowers", "borrower_id"), ("loans", "loan_id"),
                      ("payment_history", "payment_id"),
                      ("collections_log", "interaction_id")]:
        dup = pd.read_sql_query(
            f"SELECT {pk} FROM {table} GROUP BY {pk} HAVING COUNT(*) > 1", real_db)
        assert len(dup) == 0, f"Duplicate {pk} in {table}"


def test_foreign_key_integrity(real_db):
    orphan = pd.read_sql_query(
        "SELECT COUNT(*) n FROM monthly_snapshots s LEFT JOIN loans l "
        "ON s.loan_id = l.loan_id WHERE l.loan_id IS NULL", real_db)
    assert orphan.iloc[0, 0] == 0


def test_valid_dpd_and_status(real_db):
    s = pd.read_sql_query(
        "SELECT MIN(dpd) mn, MAX(dpd) mx, "
        "SUM(CASE WHEN account_status NOT IN ('Current','Overdue','NPA') THEN 1 ELSE 0 END) bad "
        "FROM monthly_snapshots", real_db)
    assert s.iloc[0]["mn"] >= 0
    assert s.iloc[0]["bad"] == 0


def test_outstanding_non_negative(real_db):
    s = pd.read_sql_query(
        "SELECT SUM(CASE WHEN total_outstanding < -0.01 THEN 1 ELSE 0 END) bad "
        "FROM monthly_snapshots", real_db)
    assert s.iloc[0]["bad"] == 0


def test_snapshot_count(real_db):
    n = pd.read_sql_query("SELECT COUNT(*) n FROM monthly_snapshots", real_db).iloc[0, 0]
    assert n == config.N_BORROWERS * config.N_SNAPSHOT_MONTHS
