"""Page 3 — Collections Workbench."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.components import ui
from app.services import data_service as ds
from app.pages import account


def render() -> None:
    ui.page_header("Collections Workbench",
                   "Prioritized, searchable and filterable collection queue.")

    queue = ds.load_queue()

    # ---- filters -------------------------------------------------------------
    f1, f2, f3, f4 = st.columns([1, 1, 1, 1])
    priority = f1.multiselect("Priority", ["Critical", "High", "Medium", "Low"],
                              default=["Critical", "High", "Medium", "Low"])
    states = sorted(queue["state"].unique())
    state = f2.multiselect("State", states, default=[])
    sectors = sorted(queue["industry_sector"].unique())
    sector = f3.multiselect("Sector", sectors, default=[])
    buckets = f4.multiselect("DPD bucket", ["B0", "B1", "B2", "B3", "B4"], default=[])

    q = queue.copy()
    if priority:
        q = q[q["priority"].isin(priority)]
    if state:
        q = q[q["state"].isin(state)]
    if sector:
        q = q[q["industry_sector"].isin(sector)]
    if buckets:
        q = q[q["dpd_bucket"].isin(buckets)]

    search = st.text_input("Search by account ID", value="")
    if search:
        q = q[q["loan_id"].str.contains(search, case=False, na=False)]

    sort_col = st.radio("Sort by", ["Priority + risk", "Outstanding", "Predicted probability", "DPD"],
                        horizontal=True)
    if sort_col == "Outstanding":
        q = q.sort_values("outstanding", ascending=False)
    elif sort_col == "Predicted probability":
        q = q.sort_values("predicted_roll_probability", ascending=False)
    elif sort_col == "DPD":
        q = q.sort_values("dpd", ascending=False)
    else:
        order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        q = q.assign(_o=q["priority"].map(order)).sort_values(["_o", "predicted_roll_probability"],
                                                              ascending=[True, False]).drop(columns="_o")

    # ---- table ---------------------------------------------------------------
    ui.section(f"Collection queue ({len(q):,} accounts)")
    show = q[["loan_id", "industry_sector", "state", "dpd", "dpd_bucket",
              "outstanding", "predicted_roll_probability", "priority",
              "broken_promise_count", "recommended_action"]].copy()
    show["outstanding"] = show["outstanding"].apply(ui.inr_lakh)
    show["predicted_roll_probability"] = show["predicted_roll_probability"].apply(ui.pct)

    event = st.dataframe(
        show, width="stretch", hide_index=True, height=420,
        on_select="rerun", selection_mode="single-row",
        column_config={
            "loan_id": st.column_config.TextColumn("Loan ID", width="small"),
            "industry_sector": st.column_config.TextColumn("Sector", width="medium"),
            "state": st.column_config.TextColumn("State", width="small"),
            "dpd": st.column_config.NumberColumn("DPD", width="small"),
            "dpd_bucket": st.column_config.TextColumn("Bucket", width="small"),
            "priority": st.column_config.TextColumn("Priority", width="small"),
            "outstanding": st.column_config.TextColumn("Outstanding", width="small"),
            "predicted_roll_probability": st.column_config.TextColumn("Predicted roll risk", width="medium"),
            "broken_promise_count": st.column_config.NumberColumn("Broken promises", width="small"),
            "recommended_action": st.column_config.TextColumn("Recommended action", width="medium"),
        },
    )

    # CSV export
    export = q[["loan_id", "borrower_id", "business_name", "industry_sector", "state",
                "dpd", "dpd_bucket", "outstanding", "predicted_roll_probability",
                "priority", "broken_promise_count", "recommended_action", "reason"]]
    st.download_button("Download filtered queue (CSV)", export.to_csv(index=False),
                       file_name="collection_queue.csv", mime="text/csv")

    # ---- detail panel --------------------------------------------------------
    if event and event.selection and event.selection.rows:
        idx = event.selection.rows[0]
        loan_id = show.iloc[idx]["loan_id"]
        st.divider()
        account.render_account_detail(loan_id)
