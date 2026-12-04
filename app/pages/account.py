"""Page 4 — Account Intelligence (single-account deep dive)."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.components import charts, ui
from app.services import data_service as ds


def render() -> None:
    ui.page_header("Account Intelligence",
                   "Detailed repayment, delinquency and collection history for one account.")

    queue = ds.load_queue()
    loan_id = st.text_input("Enter loan ID (e.g. L000123)", value="")

    if not loan_id:
        st.info("Enter a loan ID to inspect an account, or pick from the Collections Workbench.")
        return

    row = queue[queue["loan_id"] == loan_id]
    if row.empty:
        st.warning(f"Loan {loan_id} not found in the latest snapshot.")
        return
    render_account_detail(loan_id)


def render_account_detail(loan_id: str) -> None:
    """Render the full account detail panel (shared with the Workbench)."""
    queue = ds.load_queue()
    loans = ds.load_loans()
    borrowers = ds.load_borrowers()
    snap = ds.load_snapshots()
    pays = ds.load_payments()
    coll = ds.load_collections()

    q = queue[queue["loan_id"] == loan_id].iloc[0]
    l = loans[loans["loan_id"] == loan_id].iloc[0]
    b = borrowers[borrowers["borrower_id"] == l["borrower_id"]].iloc[0]

    # ---- header -------------------------------------------------------------
    st.markdown(f"### {b['business_name']}  ·  {loan_id}")
    st.caption(f"{b['industry_sector']} · {b['state']} · {b['enterprise_category']} · "
               f"business vintage {int(b['business_vintage_years'])} yrs")

    st.markdown(f"Priority: {ui.priority_badge(q['priority'])}  "
                f"· Recommended action: **{q['recommended_action']}**", unsafe_allow_html=True)
    ui.insight(f"Reason: {q['reason']}")

    # ---- loan / exposure -----------------------------------------------------
    ui.section("Loan & exposure")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sanctioned", ui.inr_lakh(l["sanctioned_amount"]))
    c2.metric("Outstanding", ui.inr_lakh(q["outstanding"]))
    c3.metric("Current DPD", f"{int(q['dpd'])} days ({q['dpd_bucket']})")
    c4.metric("Interest rate", f"{l['interest_rate']}%")

    st.caption(f"Product: {l['loan_product']} · Secured: {l['secured_status']} · "
               f"Tenure: {int(l['tenure_months'])} months · Disbursed: {l['disbursement_date']}")

    # ---- DPD & outstanding trend --------------------------------------------
    ui.section("DPD movement & outstanding trend")
    s = snap[snap["loan_id"] == loan_id].sort_values("snapshot_date")
    st.plotly_chart(
        charts.line_chart(s, "snapshot_date", ["dpd"], "Monthly DPD (days)",
                          labels={"dpd": "DPD"}),
        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True},
    )
    ui.chart_story("DPD shows how the account moved through days past due over its repayment history.")
    st.plotly_chart(
        charts.line_chart(s, "snapshot_date", ["principal_outstanding"],
                          "Principal outstanding (₹)", labels={"principal_outstanding": "Outstanding"}),
        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True},
    )
    ui.chart_story("The balance should trend down with repayments; a flat line can signal slower amortization.")

    # ---- prediction & explanation -------------------------------------------
    ui.section("Prediction & explanation")
    prob = q["predicted_roll_probability"]
    if pd.notna(prob):
        prob_label = "Roll-forward probability (secondary, B0→B1+)" if q.get("model_source") == "secondary" \
            else "Roll-forward probability (primary, B1→B2+)"
        st.metric(prob_label, f"{prob:.2%}")
    else:
        st.metric("Roll-forward probability", "Already rolled (B2+)")
    _scorecard_explanation(loan_id, str(q.get("model_source", "primary")))

    # ---- repayment history ---------------------------------------------------
    ui.section("Repayment history")
    p = pays[pays["loan_id"] == loan_id].sort_values("due_date").tail(12)
    pshow = p[["due_date", "payment_date", "due_amount", "amount_paid", "payment_status",
               "payment_delay_days", "bounce_indicator"]].copy()
    pshow["due_date"] = pshow["due_date"].dt.strftime("%d %b %Y")
    pshow["payment_date"] = pshow["payment_date"].dt.strftime("%d %b %Y")
    pshow["due_amount"] = pshow["due_amount"].apply(ui.inr)
    pshow["amount_paid"] = pshow["amount_paid"].apply(ui.inr)
    pshow.columns = ["Due", "Paid on", "Due ₹", "Paid ₹", "Status", "Delay (d)", "Bounce"]
    st.dataframe(pshow, width="stretch", hide_index=True)

    # ---- collections timeline -------------------------------------------------
    ui.section("Collections interactions")
    c = coll[coll["loan_id"] == loan_id].sort_values("interaction_date").tail(15)
    if c.empty:
        st.caption("No collection interactions recorded.")
    else:
        cshow = c[["interaction_date", "interaction_channel", "interaction_outcome",
                   "promise_to_pay_date", "promise_to_pay_amount", "promise_fulfilled"]].copy()
        cshow["interaction_date"] = cshow["interaction_date"].dt.strftime("%d %b %Y")
        cshow["promise_to_pay_date"] = cshow["promise_to_pay_date"].dt.strftime("%d %b %Y")
        cshow["promise_to_pay_amount"] = cshow["promise_to_pay_amount"].apply(ui.inr)
        cshow["promise_fulfilled"] = cshow["promise_fulfilled"].map({1: "Yes", 0: "No", "None": "—"}).fillna("—")
        cshow.columns = ["Date", "Channel", "Outcome", "PTP date", "PTP ₹", "Fulfilled"]
        st.dataframe(cshow, width="stretch", hide_index=True)


def _scorecard_explanation(loan_id: str, model_source: str = "primary"):
    from src.explainability.shap_explain import explain_scorecard_account
    models = ds.load_models()
    # B0 accounts are scored by the secondary model; everyone else by the primary.
    key = "secondary" if model_source == "secondary" else "primary"
    binner = models[key]["binner"]
    scorecard = models[key]["scorecard"]

    features = ds.load_features()
    f = features[features["loan_id"] == loan_id]
    if f.empty:
        st.info("Feature data not available for explanation.")
        return
    latest = f.sort_values("snapshot_date").iloc[-1]
    from src.feature_engineering.build_features import FEATURE_COLUMNS, CATEGORICAL_FEATURES
    feat_dict = {c: latest[c] for c in FEATURE_COLUMNS}
    for c in CATEGORICAL_FEATURES:
        feat_dict[c] = str(latest[c])

    exp = explain_scorecard_account(binner, scorecard, feat_dict)
    contrib = pd.DataFrame([
        {"feature": k, "contribution": v}
        for k, v in sorted(exp["contributions"].items(), key=lambda kv: -abs(kv[1]))
    ])
    top = contrib.head(12).iloc[::-1]
    import plotly.graph_objects as go
    palette = charts.palette()
    colors = [palette["red"] if v < 0 else palette["teal"] for v in top["contribution"]]
    fig = go.Figure(go.Bar(x=top["contribution"], y=top["feature"], orientation="h",
                           marker_color=colors))
    fig.update_layout(xaxis_title="Contribution to predicted log-odds")
    fig = charts.style_figure(fig, "Scorecard contribution · red raises risk, teal lowers it", 360)
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
    ui.chart_story("Color separates risk-raising (red) from risk-lowering (teal) feature contributions.")
    st.caption(f"Scorecard points: {exp['scorecard_points']:.0f} · "
               f"Predicted probability: {exp['probability']:.2%}")
