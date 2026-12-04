"""Page 6 — Collections Performance."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.components import charts, ui
from app.services import data_service as ds
from src.metrics import financial as fin


def render() -> None:
    ui.page_header("Collections Performance",
                   "Collection effectiveness, cure rates and promise-to-pay outcomes.")

    conn = ds.get_db()
    snap = ds.load_snapshots()
    dates = sorted(snap["snapshot_date"].dt.strftime("%Y-%m-%d").unique())
    as_of = st.selectbox("Reporting period", dates, index=len(dates) - 1)

    kpi = fin.par_metrics(conn, as_of)
    ce = fin.collection_efficiency_at(conn, as_of[:7])
    ptp = fin.ptp_metrics(conn)
    rolls = fin.roll_rates(conn)
    avg_delay = fin.average_payment_delay(conn)

    cure_now = None
    if len(rolls):
        r = rolls[rolls["snapshot_date"] == as_of]
        cure_now = r["cure_rate"].iloc[0] if len(r) and pd.notna(r["cure_rate"].iloc[0]) else None

    ui.kpi_row([
        ("Contractual dues", ui.inr_lakh(ce["contractual_due"]), f"due in {as_of[:7]}"),
        ("Amount collected", ui.inr_lakh(ce["collected"]), f"received in {as_of[:7]}"),
        ("Collection efficiency", ui.pct(ce["collection_efficiency"], 1) if ce["collection_efficiency"] is not None else "—",
         "collected / due"),
        ("Cure rate (B1→B0)", ui.pct(cure_now) if cure_now is not None else "—", "one-month cure"),
        ("PTP fulfilment", ui.pct(ptp["ptp_fulfilment_rate"]) if ptp["ptp_fulfilment_rate"] is not None else "—",
         f"{ptp['ptp_fulfilled']:,} of {ptp['ptp_count']:,}"),
        ("Successful contact rate", ui.pct(ptp["contact_success_rate"]) if ptp["contact_success_rate"] is not None else "—",
         f"avg delay {avg_delay:.1f}d"),
    ])

    ui.section("Monthly collection efficiency")
    ce_series = fin.collection_efficiency_series(conn)
    ce_series = ce_series[ce_series["period"] <= as_of[:7]]
    st.plotly_chart(charts.line_chart(ce_series, "period", ["collection_efficiency"],
                                      "Collection efficiency by month",
                                      labels={"collection_efficiency": "Efficiency"}, percent=True),
                    width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
    ui.chart_story("100% means the month’s recorded collections matched contractual dues.")

    ui.section("Amount due vs amount collected")
    dc = ce_series.copy()
    st.plotly_chart(
        charts.line_chart(dc, "period", ["collected", "contractual_due"],
                          "Collected vs contractual due (₹)",
                          labels={"collected": "Collected", "contractual_due": "Due"}),
        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True},
    )
    ui.chart_story("The gap between the lines is the amount still unmatched to scheduled dues.")

    ui.section("Cure vs roll-forward trend")
    if len(rolls):
        r = rolls[rolls["snapshot_date"] <= as_of].copy()
        st.plotly_chart(
            charts.line_chart(r, "snapshot_date", ["cure_rate", "b1_to_b2_rate_accts"],
                              "B1 cure rate vs B1→B2 roll rate",
                              labels={"cure_rate": "Cure rate", "b1_to_b2_rate_accts": "Roll rate"},
                              percent=True),
            width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True},
        )
        ui.chart_story("A cure is B1 returning to current; a roll is B1 worsening into B2.")

    ui.section("Promise-to-pay fulfilment by month")
    c = ds.load_collections()
    c["month"] = pd.to_datetime(c["interaction_date"]).dt.strftime("%Y-%m")
    ptp_m = c[c["interaction_outcome"] == "Contacted - Promise to Pay"]
    g = ptp_m.groupby("month").agg(
        ptp=("promise_fulfilled", "count"),
        fulfilled=("promise_fulfilled", "sum"),
    ).reset_index()
    g["fulfilment_rate"] = g["fulfilled"] / g["ptp"]
    g = g[g["month"] <= as_of[:7]]
    st.plotly_chart(charts.line_chart(g, "month", ["fulfilment_rate"],
                                      "PTP fulfilment rate by month",
                                      labels={"fulfilment_rate": "Fulfilment rate"}, percent=True),
                    width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
    ui.chart_story("This share shows how often a promised payment was recorded as fulfilled.")
