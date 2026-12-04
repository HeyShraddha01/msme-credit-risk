"""Financial metric tests with hand-calculated fixtures."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.metrics import financial as fin


def test_par_metrics_hand_calculated(small_db):
    m = fin.par_metrics(small_db, as_of="2024-01-31")
    # principal outstanding: L1=100 (dpd0), L2=200 (45), L3=300 (100), L4=400 (20)
    total = 1000.0
    assert m["par30"] == pytest.approx((200 + 300) / total, rel=1e-9)   # dpd >= 30
    assert m["par60"] == pytest.approx(300 / total, rel=1e-9)           # dpd >= 60
    assert m["par90"] == pytest.approx(300 / total, rel=1e-9)           # dpd >= 90
    # GNPA proxy: total_outstanding of dpd > 90 / gross total outstanding
    gross = 100 + 210 + 320 + 400
    assert m["gnpa_proxy"] == pytest.approx(320 / gross, rel=1e-9)


def test_gross_portfolio(small_db):
    g = fin.gross_portfolio(small_db, as_of="2024-01-31")
    assert g["active_accounts"] == 4
    assert g["gross_principal_outstanding"] == pytest.approx(1000.0)


def test_roll_rates(small_db):
    r = fin.roll_rates(small_db)
    row = r[r["snapshot_date"] == "2024-01-31"].iloc[0]
    # B1 opening (L4, dpd 20) -> next month B0 => roll rate 0, cure rate 1
    assert row["b1_to_b2_rate_accts"] == pytest.approx(0.0)
    assert row["cure_rate"] == pytest.approx(1.0)
    # B0 opening (L1) -> stays B0 => 0 roll
    assert row["b0_to_b1_rate"] == pytest.approx(0.0)


def test_collection_efficiency_hand_calculated(small_db):
    # January: collected = 50 (L1) + 50 (L2) = 100; due = 50 + 50 = 100 => 1.0
    ce = fin.collection_efficiency_at(small_db, period="2024-01")
    assert ce["collected"] == pytest.approx(100.0)
    assert ce["contractual_due"] == pytest.approx(100.0)
    assert ce["collection_efficiency"] == pytest.approx(1.0)


def test_ptp_metrics(small_db):
    p = fin.ptp_metrics(small_db)
    assert p["ptp_count"] == 2
    assert p["ptp_fulfilled"] == 0
    assert p["contact_success_rate"] == pytest.approx(0.75)


def test_dpd_bucket_distribution(small_db):
    d = fin.dpd_bucket_distribution(small_db, as_of="2024-01-31")
    counts = dict(zip(d["dpd_bucket"], d["accounts"]))
    assert counts["B0"] == 1 and counts["B1"] == 1 and counts["B2"] == 1 and counts["B4"] == 1
