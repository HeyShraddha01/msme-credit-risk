"""Application-level tests: module loading, formatting and artefact loading."""
from __future__ import annotations

import pandas as pd
import pytest

from app.components import ui


def test_inr_indian_grouping():
    assert ui.inr(1234) == "₹1,234"
    assert ui.inr(1234567) == "₹12,34,567"
    assert ui.inr(10000000) == "₹1,00,00,000"
    assert ui.inr(-500) == "-₹500"


def test_inr_lakh_crore():
    assert "lakh" in ui.inr_lakh(250_000)
    assert "crore" in ui.inr_crore(25_000_000)


def test_pct_formatting():
    assert ui.pct(0.1678) == "16.78%"


def test_app_modules_import():
    import app.streamlit_app  # noqa: F401
    import app.pages.overview  # noqa: F401
    import app.pages.workbench  # noqa: F401
    import app.pages.account  # noqa: F401
    import app.pages.model_perf  # noqa: F401


def test_priority_assignment_rules():
    from src.collections.prioritization import assign_priority
    label, reasons = assign_priority(0.65, 10, 500_000, 0, 0.5, "primary")
    assert label == "Critical"          # B1 prob >= 60%
    label2, _ = assign_priority(0.05, 70, 500_000, 0, 0.5, "already_rolled")
    assert label2 == "Critical"         # already-rolled DPD escalation
    label3, _ = assign_priority(0.05, 5, 500_000, 0, 0.5, "primary")
    assert label3 == "Low"
    label4, _ = assign_priority(0.05, 0, 500_000, 0, 0.5, "secondary")
    assert label4 in ("Low", "Medium")  # B0 early warning never Critical/High


def test_model_artefacts_load():
    from src import config
    if not (config.MODELS_DIR / "primary_scorecard.joblib").exists():
        pytest.skip("Models not trained.")
    import joblib
    pkg = joblib.load(config.MODELS_DIR / "primary_scorecard.joblib")
    assert "binner" in pkg and "scorecard" in pkg and "encoder" in pkg


def test_metrics_json_structure():
    from src import config
    import json
    p = config.REPORTS_DIR / "model_metrics.json"
    if not p.exists():
        pytest.skip("Metrics not generated.")
    m = json.loads(p.read_text())
    assert "primary" in m and "secondary" in m
