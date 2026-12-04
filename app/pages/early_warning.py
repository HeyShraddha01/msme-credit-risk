"""Page 2 — Early Warning System."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.components import charts, ui
from app.services import data_service as ds


def render() -> None:
    ui.page_header("Early Warning System",
                   "Predicted roll-forward risk for accounts currently in B1 (and B0).")

    queue = ds.load_queue()
    threshold = st.slider("Risk probability threshold", 0.05, 0.95, 0.35, 0.05,
                          key="risk_threshold")

    b1 = queue[queue["dpd_bucket"] == "B1"].copy()
    b0 = queue[queue["dpd_bucket"] == "B0"].copy()

    high_b1 = b1[b1["predicted_roll_probability"] >= threshold]

    ui.kpi_row([
        ("Eligible for scoring (B1)", f"{len(b1):,}", "primary model"),
        ("High-risk accounts", f"{len(high_b1):,}", f"prob >= {threshold:.0%}"),
        ("Mean predicted probability", f"{b1['predicted_roll_probability'].mean():.2%}" if len(b1) else "—",
         "B1 cohort"),
        ("High-risk exposure", ui.inr_crore(high_b1["outstanding"].sum()),
         "B1 accounts above threshold"),
    ])

    ui.probability_threshold_scale(threshold)

    ui.section("Predicted vs actual")
    col1, col2 = st.columns([1, 1])
    with col1:
        st.plotly_chart(charts.histogram(b1["predicted_roll_probability"],
                                         "B1 risk probability distribution", threshold=threshold),
                        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story("The dashed line is your selected review cutoff; bars to its right are above it.")
    with col2:
        # risk segmentation
        seg = pd.DataFrame({
            "segment": ["Critical (>=60%)", "High (35-60%)", "Medium (15-35%)", "Low (<15%)"],
            "accounts": [
                int((b1["predicted_roll_probability"] >= 0.60).sum()),
                int(((b1["predicted_roll_probability"] >= 0.35) & (b1["predicted_roll_probability"] < 0.60)).sum()),
                int(((b1["predicted_roll_probability"] >= 0.15) & (b1["predicted_roll_probability"] < 0.35)).sum()),
                int((b1["predicted_roll_probability"] < 0.15).sum()),
            ],
        })
        st.plotly_chart(charts.bar_chart(seg, "segment", "accounts",
                                         "Risk segmentation (B1)"),
                        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story("The four bands turn predicted probability into a consistent review order.")

    ui.section("Sector-level predicted risk (B1)")
    if len(b1):
        sector_risk = b1.groupby("industry_sector")["predicted_roll_probability"].mean().sort_values(ascending=False)
        sdf = sector_risk.reset_index().rename(columns={"predicted_roll_probability": "risk"})
        st.plotly_chart(charts.percentage_bar_chart(sdf.head(10), "industry_sector", "risk",
                                                    "Mean predicted roll probability by sector"),
                        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story("Higher bars indicate more accounts in that sector are expected to worsen within 30 days.")

    ui.section("DPD transition matrix")
    _transition_matrix()

    ui.section("Actual vs predicted by time cohort")
    _actual_vs_predicted()


def _transition_matrix():
    snap = ds.load_snapshots()
    latest = snap["snapshot_date"].max()
    prev = latest - pd.DateOffset(months=1)
    a = snap[snap["snapshot_date"] == prev][["loan_id", "dpd_bucket"]].rename(columns={"dpd_bucket": "from"})
    b = snap[snap["snapshot_date"] == latest][["loan_id", "dpd_bucket"]].rename(columns={"dpd_bucket": "to"})
    t = a.merge(b, on="loan_id")
    mat = pd.crosstab(t["from"], t["to"]).reindex(index=["B0", "B1", "B2", "B3", "B4"],
                                                  columns=["B0", "B1", "B2", "B3", "B4"]).fillna(0)
    mat_pct = mat.div(mat.sum(axis=1), axis=0).round(3)
    st.dataframe(
        mat_pct.astype(str) + " (" + mat.astype(int).astype(str) + ")",
        width="stretch",
    )
    st.caption("Row = opening bucket, column = bucket one month later (share and count).")


def _actual_vs_predicted():
    tp = ds.load_test_predictions()
    if tp.empty:
        st.info("No out-of-time predictions available.")
        return
    g = tp.groupby("snapshot_date").agg(
        predicted=("predicted_probability", "mean"),
        actual=("primary_target", "mean"),
    ).reset_index()
    g["snapshot_date"] = g["snapshot_date"].dt.strftime("%Y-%m")
    st.plotly_chart(
        charts.line_chart(g, "snapshot_date", ["predicted", "actual"],
                          "Mean predicted vs actual roll-forward rate",
                          labels={"predicted": "Predicted", "actual": "Actual"}, percent=True),
        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True},
    )
    ui.chart_story("When the two lines track closely, predicted risk is aligned with observed outcomes by month.")
