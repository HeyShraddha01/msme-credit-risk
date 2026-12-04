"""Formatting and reusable UI primitives (Indian currency, KPI cards, badges)."""
from __future__ import annotations

from html import escape

import streamlit as st

from app.styles.theme import COLORS, PRIORITY_COLORS


# ---------------------------------------------------------------------------
# Number formatting (Indian grouping)
# ---------------------------------------------------------------------------
def _indian_group(s: str) -> str:
    if len(s) <= 3:
        return s
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.insert(0, rest)
    return ",".join(parts) + "," + last3


def inr(v, decimals: int = 0) -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    neg = v < 0
    v = abs(round(v, decimals))
    s = f"{v:.{decimals}f}"
    int_part, _, frac = s.partition(".")
    out = "₹" + _indian_group(int_part)
    if decimals:
        out += "." + frac
    return ("-" if neg else "") + out


def inr_lakh(v) -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    return f"₹{v / 1e5:,.2f} lakh"


def inr_crore(v) -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    return f"₹{v / 1e7:,.2f} crore"


def pct(v, decimals: int = 2) -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "—"
    return f"{v * 100:.{decimals}f}%"


def date_fmt(d) -> str:
    if d is None:
        return "—"
    return pd_date(d).strftime("%d %b %Y")


def pd_date(d):
    import pandas as pd
    return pd.to_datetime(d)


# ---------------------------------------------------------------------------
# UI primitives
# ---------------------------------------------------------------------------
def page_header(title: str, subtitle: str = "") -> None:
    page = st.session_state.get("active_page", title)
    page_names = [
        "Portfolio Overview", "Early Warning System", "Collections Workbench",
        "Account Intelligence", "Model Performance", "Collections Performance",
        "Data & Methodology",
    ]
    chapter = page_names.index(page) + 1 if page in page_names else 1
    st.markdown(
        f'<div class="workspace-label"><span>RISK &amp; COLLECTIONS WORKSPACE</span>'
        f'<span class="chapter-index">CHAPTER {chapter:02d} <i>/ 07</i></span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="page-sub">{subtitle}</div>', unsafe_allow_html=True)


def section(title: str) -> None:
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def story_step(kicker: str, title: str, summary: str) -> None:
    """Editorial question + one-line answer for a narrative chapter."""
    st.markdown(
        f'<div class="story-step"><span>{escape(kicker)}</span>'
        f'<h2>{escape(title)}</h2><p>{escape(summary)}</p></div>',
        unsafe_allow_html=True,
    )


def chart_story(text: str) -> None:
    """A concise reading cue that tells people what a chart answers."""
    st.markdown(f'<p class="chart-story">{escape(text)}</p>', unsafe_allow_html=True)


def dpd_threshold_scale() -> None:
    """Accessible delinquency threshold key with an ordered risk gradient."""
    items = [
        ("B0", "0 days", "Current"),
        ("B1", "1–30 days", "Early delay"),
        ("B2", "31–60 days", "Rising risk"),
        ("B3", "61–90 days", "Severe delay"),
        ("B4", "> 90 days", "Critical"),
    ]
    rows = "".join(
        f'<div class="threshold-item threshold-{bucket.lower()}">'
        f'<b>{bucket}</b><span>{days}</span><small>{meaning}</small></div>'
        for bucket, days, meaning in items
    )
    st.markdown(
        '<div class="threshold-key" role="group" aria-label="Days past due thresholds, from current to critical">'
        '<div class="threshold-gradient" aria-hidden="true"></div>'
        f'<div class="threshold-items">{rows}</div></div>',
        unsafe_allow_html=True,
    )


def probability_threshold_scale(active: float = 0.35) -> None:
    """Show the existing operational probability bands and current cutoff."""
    bands = [
        ("Low", "< 15%", "Observe"),
        ("Watch", "15–<35%", "Review"),
        ("High", "35–<60%", "Prioritize"),
        ("Critical", "≥ 60%", "Act first"),
    ]
    rows = "".join(
        f'<div class="probability-band band-{index + 1}"><b>{name}</b>'
        f'<span>{span}</span><small>{meaning}</small></div>'
        for index, (name, span, meaning) in enumerate(bands)
    )
    st.markdown(
        f'<div class="probability-key" role="group" aria-label="Risk bands; current action threshold {active:.0%}">'
        f'<div class="probability-current">Current cutoff <b>{active:.0%}</b></div>'
        f'<div class="probability-bands">{rows}</div></div>',
        unsafe_allow_html=True,
    )


def kpi_row(items: list[tuple[str, str, str]]) -> None:
    """items: list of (label, value, sub) rendered as a responsive KPI strip."""
    cards = "".join(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div><div class="kpi-sub">{sub}</div></div>'
        for label, value, sub in items
    )
    st.markdown(f'<div class="kpi-row kpi-count-{len(items)}">{cards}</div>', unsafe_allow_html=True)


def insight(text: str) -> None:
    st.markdown(f'<div class="insight-box">{text}</div>', unsafe_allow_html=True)


def narrative_note(label: str, text: str) -> None:
    st.markdown(
        f'<div class="narrative-note"><span>{label}</span><p>{text}</p></div>',
        unsafe_allow_html=True,
    )


def priority_badge(priority: str) -> str:
    cls = {"Critical": "badge-critical", "High": "badge-high",
           "Medium": "badge-medium", "Low": "badge-low"}.get(priority, "badge-low")
    return f'<span class="badge {cls}">{priority}</span>'
