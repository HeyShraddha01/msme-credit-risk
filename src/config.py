"""Central configuration: paths, constants, seed and business definitions.

Everything in the project derives its runtime configuration from this module so
that the pipeline is reproducible and self-contained (relative paths only).
"""
from __future__ import annotations

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
SEED = 42

# ---------------------------------------------------------------------------
# Project root (this file lives in src/, project root is one level up)
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent

DATA_RAW_DIR = ROOT_DIR / "data" / "raw"
DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DATA_DB_DIR = ROOT_DIR / "data" / "database"
MODELS_DIR = ROOT_DIR / "models"
REPORTS_DIR = ROOT_DIR / "reports"
SQL_DIR = ROOT_DIR / "sql"
DOCS_DIR = ROOT_DIR / "docs"

DB_PATH = DATA_DB_DIR / "msme_credit_risk.db"

for _d in (DATA_RAW_DIR, DATA_PROCESSED_DIR, DATA_DB_DIR, MODELS_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Time configuration
# ---------------------------------------------------------------------------
N_BORROWERS = 15_000
N_SNAPSHOT_MONTHS = 18

# The panel window: 18 month-end snapshots.
FIRST_SNAPSHOT_MONTH = "2023-05"
LAST_SNAPSHOT_MONTH = "2024-10"

# Loans are disbursed between 1 and MAX_VINTAGE_MONTHS months before the window.
MAX_VINTAGE_MONTHS = 24

# Loan tenure bounds (months).
MIN_TENURE_MONTHS = 24
MAX_TENURE_MONTHS = 60

# Illustrative sanctioned amount bounds (INR).
MIN_SANCTIONED = 50_000
MAX_SANCTIONED = 2_500_000

# ---------------------------------------------------------------------------
# DPD bucket definitions (monthly, term-loan convention)
# ---------------------------------------------------------------------------
# B0: 0 DPD, B1: 1-30, B2: 31-60, B3: 61-90, B4: 90+.
DPD_BUCKET_LABELS = ["B0", "B1", "B2", "B3", "B4"]

# GNPA proxy threshold (simplified term-loan convention): > 90 DPD.
GNPA_DPD_THRESHOLD = 90

# ---------------------------------------------------------------------------
# Model validation split (chronological, month-end boundaries)
# ---------------------------------------------------------------------------
# train: <= SPLIT_TRAIN_END; validation: <= SPLIT_VAL_END; test: <= SPLIT_TEST_END.
# The final snapshot month (2024-10) has no 30-day outcome and is excluded.
SPLIT_TRAIN_END = "2024-01-31"
SPLIT_VAL_END = "2024-05-31"
SPLIT_TEST_END = "2024-09-30"

# ---------------------------------------------------------------------------
# Portfolio segmentation
# ---------------------------------------------------------------------------
INDUSTRY_SECTORS = [
    "Textiles & Apparel",
    "Food Processing",
    "Retail Trade",
    "Wholesale Trade",
    "Auto Components",
    "Engineering & Fabrication",
    "Chemicals & Plastics",
    "Construction & Infra",
    "Logistics & Transport",
    "Tourism & Hospitality",
    "IT & ITES",
    "Healthcare & Pharma",
    "Agriculture & Allied",
    "Professional Services",
]

STATES = [
    "Maharashtra",
    "Gujarat",
    "Tamil Nadu",
    "Karnataka",
    "Uttar Pradesh",
    "Delhi",
    "West Bengal",
    "Rajasthan",
    "Telangana",
    "Punjab",
    "Haryana",
    "Madhya Pradesh",
    "Andhra Pradesh",
    "Kerala",
]

# Sector-level base risk weights (synthetic, internal modelling assumption).
# Higher value => higher baseline propensity for repayment stress.
SECTOR_RISK_WEIGHTS = {
    "Textiles & Apparel": 0.16,
    "Food Processing": 0.12,
    "Retail Trade": 0.14,
    "Wholesale Trade": 0.13,
    "Auto Components": 0.11,
    "Engineering & Fabrication": 0.12,
    "Chemicals & Plastics": 0.10,
    "Construction & Infra": 0.20,
    "Logistics & Transport": 0.15,
    "Tourism & Hospitality": 0.18,
    "IT & ITES": 0.06,
    "Healthcare & Pharma": 0.08,
    "Agriculture & Allied": 0.17,
    "Professional Services": 0.09,
}

ENTERPRISE_CATEGORIES = ["Micro", "Small", "Medium"]
REGISTRATION_TYPES = [
    "Udyam Registered",
    "GST Registered",
    "Private Limited",
    "LLP",
    "Partnership",
    "Sole Proprietorship",
]
LOAN_PRODUCTS = [
    "MSME Term Loan - Working Capital",
    "MSME Term Loan - Machinery Purchase",
    "MSME Term Loan - Business Expansion",
    "Equipment Finance",
    "MSME Business Loan (Unsecured)",
]

# ---------------------------------------------------------------------------
# Collections priority policy (internal business conventions, NOT RBI-prescribed)
# ---------------------------------------------------------------------------
PRIORITY_THRESHOLDS = {
    "Critical": 0.60,
    "High": 0.35,
    "Medium": 0.15,
    # below Medium threshold => Low
}


def priority_category(roll_probability: float) -> str:
    """Map a predicted roll-forward probability to a priority category."""
    if roll_probability >= PRIORITY_THRESHOLDS["Critical"]:
        return "Critical"
    if roll_probability >= PRIORITY_THRESHOLDS["High"]:
        return "High"
    if roll_probability >= PRIORITY_THRESHOLDS["Medium"]:
        return "Medium"
    return "Low"
