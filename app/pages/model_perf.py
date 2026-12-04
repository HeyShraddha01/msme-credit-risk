"""Page 5 — Model Performance."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from app.components import charts, ui
from app.services import data_service as ds
from src.validation import metrics as vm

MODEL_LABELS = {"scorecard": "Logistic scorecard (primary)",
                "random_forest": "Random Forest",
                "xgboost": "XGBoost"}
PROB_COLS = {"scorecard": "predicted_probability",
             "random_forest": "rf_probability",
             "xgboost": "xgb_probability"}


def render() -> None:
    ui.page_header("Model Performance",
                   "Discrimination, calibration, stability and explainability.")

    tp = ds.load_test_predictions()
    mj = ds.load_metrics()

    if tp.empty or not mj:
        st.warning("Model artefacts not found — run the training pipeline first.")
        return

    primary = mj.get("primary", {})

    ui.section("Development vs out-of-time (test) metrics")
    _metrics_table(primary)

    ui.section("Model comparison (out-of-time)")
    _comparison_chart(primary)
    ui.chart_story("The selected scorecard favors interpretability; compare AUC, Gini and KS with its challengers.")

    ui.section("Discrimination & calibration of the selected model")
    sel = st.selectbox("Model", list(MODEL_LABELS.keys()),
                       format_func=lambda k: MODEL_LABELS[k])
    _model_detail(tp, sel)

    ui.section("SHAP global importance")
    _shap_importance(sel)

    ui.section("Population Stability Index")
    psi = ds.load_psi()
    if not psi.empty:
        st.plotly_chart(charts.psi_chart(psi), width="stretch",
                        config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story("PSI below 0.10 is stable, 0.10–0.25 is a warning, and above 0.25 signals material drift.")
    else:
        st.info("No PSI data.")

    ui.section("Methodology & limitations")
    _methodology()


def _metrics_table(primary: dict):
    rows = []
    for model, label in MODEL_LABELS.items():
        m = primary.get(model, {})
        t = m.get("test", {})
        v = m.get("validation", {})
        rows.append({
            "Model": label,
            "Val AUC": round(v.get("roc_auc", 0), 3),
            "Test AUC": round(t.get("roc_auc", 0), 3),
            "Gini": round(t.get("gini", 0), 3),
            "KS": round(t.get("ks", 0), 3),
            "Brier": round(t.get("brier", 0), 4),
            "Top-decile lift": round(t.get("lift_at_top_decile", 0) or 0, 2),
        })
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    st.caption("Metrics computed on the chronological validation and out-of-time test cohorts.")


def _comparison_chart(primary: dict):
    df = pd.DataFrame([
        {"model": MODEL_LABELS[m], "AUC": primary[m]["test"]["roc_auc"],
         "Gini": primary[m]["test"]["gini"], "KS": primary[m]["test"]["ks"]}
        for m in MODEL_LABELS
    ])
    melted = df.melt(id_vars="model", var_name="metric", value_name="value")
    import plotly.express as px
    p = charts.palette()
    fig = px.bar(melted, x="model", y="value", color="metric", barmode="group",
                 color_discrete_sequence=[p["teal"], p["blue"], p["amber"]])
    fig.update_traces(marker_line_width=0)
    fig.update_layout(colorway=[p["teal"], p["blue"], p["amber"]],
                      barmode="group")
    fig = charts.style_figure(fig, "Out-of-time model comparison", 320)
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
    ui.chart_story("Higher bars show a model’s lift in separating future roll-forward accounts from the rest.")


def _model_detail(tp: pd.DataFrame, sel: str):
    y = tp["primary_target"].astype(int).to_numpy()
    prob = tp[PROB_COLS[sel]].to_numpy()

    auc = vm.classification_metrics(y, prob)["roc_auc"]
    roc = vm.roc_curve_data(y, prob)
    pr = vm.pr_curve_data(y, prob)
    cal = vm.calibration_curve_data(y, prob)

    c1, c2 = st.columns([1, 1])
    with c1:
        st.plotly_chart(charts.roc_chart(roc["fpr"], roc["tpr"], auc),
                        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story("Curves farther above the diagonal rank future roll-forward accounts more reliably.")
    with c2:
        st.plotly_chart(charts.pr_chart(pr["precision"], pr["recall"]),
                        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story("This view shows the precision trade-off as the model catches more positive cases.")

    c3, c4 = st.columns([1, 1])
    with c3:
        # confusion matrix at the base rate threshold
        base = float(y.mean())
        yp = (prob >= base).astype(int)
        tn = int(((yp == 0) & (y == 0)).sum())
        fp = int(((yp == 1) & (y == 0)).sum())
        fn = int(((yp == 0) & (y == 1)).sum())
        tpp = int(((yp == 1) & (y == 1)).sum())
        st.plotly_chart(charts.confusion_heatmap({"tn": tn, "fp": fp, "fn": fn, "tp": tpp}),
                        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story(f"At the base-rate cutoff ({base:.1%}), cells count correct and incorrect classifications.")
    with c4:
        st.plotly_chart(charts.calibration_chart(cal["prob_true"], cal["prob_pred"]),
                        width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
        ui.chart_story("A calibrated model tracks the diagonal: predicted risk matches observed frequency.")


def _shap_importance(sel: str):
    imp = ds.load_shap_importance()
    key = "scorecard" if sel == "scorecard" else "xgb"
    df = imp.get(key)
    if df is None or df.empty:
        st.info("SHAP importance not available for this model.")
        return
    st.plotly_chart(charts.shap_bar(df, top_n=15),
                    width="stretch", config={"displaylogo": False, "displayModeBar": False, "scrollZoom": False, "responsive": True})
    ui.chart_story("The longest bars are the features with the greatest average influence on model output.")


def _methodology():
    with st.expander("Model methodology", expanded=False):
        st.markdown("""
- **Target**: account currently in B1 rolling to B2+ (DPD ≥ 31) within 30 days.
- **Features**: WoE-transformed behavioural predictors (payment, delinquency, exposure, business, collections).
- **Primary model**: logistic regression on WoE (interpretable scorecard).
- **Challengers**: Random Forest and XGBoost on one-hot features.
- **Validation**: chronological split (train ≤ 2024-01, validation ≤ 2024-05, test ≤ 2024-09), out-of-time testing.
- **Metrics**: ROC-AUC, Gini (2·AUC−1), KS, precision/recall, Brier, top-decile lift, PSI.
        """)
    with st.expander("Limitations", expanded=False):
        st.markdown("""
- Synthetic data: relationships are cleaner than real lender data; out-of-time AUC is **not** transferable to production.
- No real lender validation; not a regulatory compliance system.
- Thresholds are internal monitoring conventions, not RBI-prescribed values.
- The model estimates roll-forward probability, not loan default; it is a decision-support aid requiring human oversight.
        """)
