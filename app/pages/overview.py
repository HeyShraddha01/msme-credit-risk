"""Page 1 — a guided visual story of portfolio health and emerging stress."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.components import charts, ui
from app.services import data_service as ds
from src.metrics import financial as fin


def render() -> None:
    snap = ds.load_snapshots()
    dates = sorted(snap["snapshot_date"].dt.strftime("%Y-%m-%d").unique())
    as_of = st.session_state.get("overview_reporting_period", dates[-1])
    conn = ds.get_db()

    kpi = fin.par_metrics(conn, as_of)
    gross = fin.gross_portfolio(conn, as_of)
    efficiency = fin.collection_efficiency_at(conn, as_of[:7])
    current_index = dates.index(as_of)
    previous_date = dates[max(0, current_index - 1)]
    previous_kpi = fin.par_metrics(conn, previous_date)
    par30_delta = kpi["par30"] - previous_kpi["par30"]
    has_prior_period = current_index > 0
    trend_title = (f"01 · Delinquency is moving "
                   f"{'upward' if par30_delta > 0 else 'downward' if par30_delta < 0 else 'steady'}") \
        if has_prior_period else "01 · Establish the portfolio baseline"
    par30_change = (f"{'+' if par30_delta >= 0 else ''}{par30_delta * 100:.1f}pp vs prior month"
                    if has_prior_period else "first available snapshot")

    # Chapter 1: establish the book and its main signal.
    with st.container(key="story-frame-1"):
        st.markdown(
            f'<div class="story-meta"><span class="story-meta-mark">01</span> THE PORTFOLIO · {as_of[:7]}</div>'
            f'<h1 class="story-headline">{gross["active_accounts"]:,} loans. '
            f'<em>{kpi["par30"]:.1%}</em> already 30+ days overdue.</h1>'
            '<p class="story-project-line">Follow repayment stress from its first signal to the accounts, '
            'sectors, and regions that need a closer look.</p>',
            unsafe_allow_html=True,
        )
        date_col, _ = st.columns([1.35, 2.65])
        with date_col:
            as_of = st.selectbox("Reporting period", dates, index=len(dates) - 1,
                                 format_func=ui.date_fmt, key="overview_reporting_period")
        st.markdown('<div class="story-route-hint"><span>PORTFOLIO SIGNAL</span><span>Click a chart point to open its chapter ↗</span></div>',
                    unsafe_allow_html=True)
        ui.kpi_row([
            ("Active accounts", f"{gross['active_accounts']:,}", "loans on book"),
            ("Gross outstanding", ui.inr_crore(gross["gross_principal_outstanding"]), "principal"),
            ("PAR30", ui.pct(kpi["par30"]), par30_change),
        ])
        par = fin.par_series(conn)
        par = par[par["snapshot_date"] <= as_of]
        st.plotly_chart(
            charts.line_chart(par, "snapshot_date", ["par30", "par60", "par90"],
                              trend_title,
                              labels={"par30": "30+ days", "par60": "60+ days", "par90": "90+ days"},
                              height=300, percent=True),
            width="stretch", config=charts.plot_config(),
            alt="Monthly trend in portfolio at risk after 30, 60 and 90 days past due.",
            key="overview-par-trend", on_select=lambda: _navigate_to("Collections Performance"),
            selection_mode="points",
        )
        if has_prior_period:
            ui.chart_story(
                f"PAR30 is {abs(par30_delta) * 100:.1f} percentage points "
                f"{'higher' if par30_delta >= 0 else 'lower'} than {previous_date[:7]}; "
                "the three lines show whether the pressure is spreading into older arrears."
            )
        else:
            ui.chart_story("This is the first available snapshot; the three lines establish a baseline for future comparison.")

    bucket = fin.dpd_bucket_distribution(conn, as_of)
    # Chapter 2: translate the risk gradient into human-readable time bands.
    with st.container(key="story-frame-2"):
        ui.story_step(
            "02 · DEPTH OF DELAY",
            "How far behind are repayments?",
            "Each step to the right means more time overdue and less room for a quick cure.",
        )
        ui.dpd_threshold_scale()
        st.plotly_chart(
            charts.bucket_distribution_chart(bucket, height=285), width="stretch",
            config=charts.plot_config(),
            alt="Account count by delinquency bucket, from current to more than 90 days overdue.",
            key="overview-dpd-buckets", on_select=lambda: _navigate_to("Early Warning System"),
            selection_mode="points",
        )
        ui.chart_story(
            f"{int(bucket.loc[bucket['dpd_bucket'].isin(['B2', 'B3', 'B4']), 'accounts'].sum()):,} accounts "
            "are already 31+ days overdue; the warmer colors mark the later-stage buckets."
        )
        ui.kpi_row([
            ("PAR90", ui.pct(kpi["par90"]), "share of principal 90+ days overdue"),
            ("GNPA proxy", ui.pct(kpi["gnpa_proxy"]), "simplified >90 DPD convention"),
            ("Collection efficiency", ui.pct(efficiency["collection_efficiency"], 1)
             if efficiency["collection_efficiency"] is not None else "—", f"for {as_of[:7]}"),
        ])

    sector = fin.sector_summary(conn, as_of)
    state = fin.state_summary(conn, as_of)
    # Chapter 3: locate concentration without burying the reader in a table.
    with st.container(key="story-frame-3"):
        ui.story_step(
            "03 · CONCENTRATION",
            "Where is stress gathering?",
            "Compare delinquency by sector and state to see where a portfolio-wide average hides local pressure.",
        )
        sector_col, state_col = st.columns([1.1, 1])
        with sector_col:
            st.plotly_chart(
                charts.percentage_bar_chart(sector.head(8), "industry_sector", "par30",
                                            "Sector PAR30 · highest first", height=320),
                width="stretch", config=charts.plot_config(),
                alt="Eight sectors ranked by portfolio at risk after 30 days.",
                key="overview-sector-risk", on_select=lambda: _navigate_to("Collections Workbench"),
                selection_mode="points",
            )
            ui.chart_story("A high sector PAR30 marks a concentration to investigate, not a cause by itself.")
        with state_col:
            state_risk = state.sort_values("par30", ascending=False).head(8)
            st.plotly_chart(
                charts.percentage_bar_chart(state_risk, "state", "par30",
                                            "State PAR30 · highest first", height=320),
                width="stretch", config=charts.plot_config(),
                alt="Eight states ranked by portfolio at risk after 30 days.",
                key="overview-state-risk", on_select=lambda: _navigate_to("Collections Workbench"),
                selection_mode="points",
            )
            ui.chart_story("The state view shows where regional averages differ from the whole book.")
        with st.expander("Open the full state portfolio table"):
            show = state.head(14).copy()
            show["exposure"] = show["exposure"].apply(ui.inr_lakh)
            show["par30"] = show["par30"].apply(ui.pct)
            show.columns = ["State", "Accounts", "Exposure (₹ lakh)", "PAR30"]
            st.dataframe(show, width="stretch", hide_index=True)

    # Chapter 4: close the story with a concrete next investigation.
    queue = ds.load_queue()
    b1 = queue[queue["dpd_bucket"] == "B1"]
    threshold = st.session_state.get("risk_threshold", 0.35)
    high_b1 = b1[b1["predicted_roll_probability"] >= threshold]
    with st.container(key="story-frame-4"):
        ui.story_step(
            "04 · NEXT INVESTIGATION",
            "Which accounts deserve an earlier look?",
            "The early-warning model ranks B1 accounts by the chance they move into 31+ days past due.",
        )
        left, right = st.columns([1, 1.25], vertical_alignment="center")
        with left:
            st.markdown(
                f'<div class="story-focus"><span>ABOVE THE CURRENT REVIEW CUTOFF</span>'
                f'<strong>{len(high_b1):,}</strong>'
                f'<small>of {len(b1):,} early-delay accounts · {threshold:.0%}+ predicted roll risk</small></div>',
                unsafe_allow_html=True,
            )
            ui.probability_threshold_scale(threshold)
        with right:
            if len(sector) and sector["par30"].notna().any():
                top_sector = sector.iloc[0]
                ui.chart_story(
                    f"Start with the highest observed sector PAR30: {top_sector['industry_sector']} "
                    f"at {top_sector['par30']:.1%}. Then check account-level evidence before acting."
                )
            ui.chart_story("For the next account-level signal, return to the network map and select node 02.")
        st.caption("Illustrative synthetic portfolio · thresholds are review bands, not lending decisions.")


def _navigate_to(page: str) -> None:
    """Move the top chapter control before the next Streamlit rerun."""
    st.session_state["page_choice"] = page
