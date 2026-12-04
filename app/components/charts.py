"""Plotly chart builders with a consistent institutional theme."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from app.styles.theme import COLORS


def _palette():
    dark = False
    try:
        import streamlit as st
        dark = st.session_state.get("ui_theme", "Light") == "Dark"
    except Exception:
        pass
    if dark:
        return {"text": "#EAF6FB", "muted": "#A9C0CF", "title": "#F5FAFF",
                "grid": "#284156", "zero": "#47657B", "surface": "#101A2A",
                "teal": "#3DCDE7", "blue": "#A58BFF", "amber": "#FFD166",
                "red": "#FF748A", "line": "#839BAD", "soft": "#20374B",
                "cyan": "#51D9EA", "violet": "#BAA9FF",
                "risk0": "#3BE0AA", "risk1": "#FFD166", "risk2": "#FFA65C",
                "risk3": "#FF7D83", "risk4": "#F274A2"}
    return {"text": "#203541", "muted": "#526975", "title": "#152A37",
            "grid": "#D8E4E8", "zero": "#B9CBD2", "surface": "#FFFFFF",
            "teal": "#076D83", "blue": "#6652CC", "amber": "#825800",
            "red": "#B13B52", "line": "#91A5AC", "soft": "#E8F0F3",
            "cyan": "#076D83", "violet": "#6552DC",
            "risk0": "#06746D", "risk1": "#5F7100", "risk2": "#805600",
            "risk3": "#A83A23", "risk4": "#AE3037"}


def palette():
    """Theme-aware chart colors for charts composed directly by pages."""
    return _palette()


def plot_config() -> dict:
    """Keep data hover available while removing export and zoom controls."""
    return {"displaylogo": False, "displayModeBar": False,
            "scrollZoom": False, "responsive": True}


def style_figure(fig: go.Figure, title: str, height: int = 320):
    return _style(fig, title, height)


def _style(fig: go.Figure, title: str, height: int = 320, yaxis_title: str = None):
    p = _palette()
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color=p["title"], family="Inter, sans-serif"), x=0.02, xanchor="left"),
        height=height,
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif", color=p["text"]),
        paper_bgcolor=p["surface"],
        plot_bgcolor=p["surface"],
        margin=dict(l=22, r=18, t=48, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    if yaxis_title:
        fig.update_yaxes(title=yaxis_title)
    fig.update_xaxes(gridcolor=p["grid"], zerolinecolor=p["zero"], automargin=True,
                     tickfont=dict(color=p["muted"]), title_font=dict(color=p["muted"]))
    fig.update_yaxes(gridcolor=p["grid"], zerolinecolor=p["zero"], automargin=True,
                     tickfont=dict(color=p["muted"]), title_font=dict(color=p["muted"]))
    fig.update_layout(legend=dict(font=dict(color=p["text"]), bgcolor="rgba(0,0,0,0)",
                                  borderwidth=0, itemclick="toggle", itemdoubleclick="toggleothers"),
                      hoverlabel=dict(bgcolor=p["surface"], bordercolor=p["grid"],
                                      font=dict(color=p["text"], family="Inter, sans-serif", size=12)),
                      separators=".,")
    fig.update_traces(hoverlabel=dict(namelength=-1))
    return fig


def line_chart(df: pd.DataFrame, x: str, y_cols: list[str], title: str,
               labels: dict | None = None, height: int = 320,
               label_endpoints: bool = False, percent: bool = False) -> go.Figure:
    fig = go.Figure()
    p = _palette()
    line_colors = [p["teal"], p["cyan"], p["coral"] if "coral" in p else p["red"], p["amber"], p["violet"]]
    for idx, c in enumerate(y_cols):
        name = (labels or {}).get(c, c)
        color = line_colors[idx % len(line_colors)]
        text = [""] * max(0, len(df) - 1) + [name] if label_endpoints and len(df) else None
        fig.add_trace(go.Scatter(x=df[x], y=df[c], mode="lines+markers+text" if text else "lines+markers",
                                 name=name, line=dict(width=3, color=color, shape="spline", smoothing=.45),
                                 marker=dict(size=6, color=color, line=dict(width=2, color=_palette()["surface"])),
                                 text=text, textposition="middle right", textfont=dict(color=color, size=11),
                                 hovertemplate=(f"%{{x}}<br>{name}: %{{y:.1%}}<extra></extra>" if percent
                                                else f"%{{x}}<br>{name}: %{{y:,.3f}}<extra></extra>")))
    fig = _style(fig, title, height)
    if percent:
        fig.update_yaxes(tickformat=".0%")
    return fig


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str, horizontal: bool = False,
              color: str = COLORS["teal"], height: int = 320) -> go.Figure:
    color = _palette()["teal"]
    if horizontal:
        fig = go.Figure(go.Bar(x=df[y], y=df[x], orientation="h",
                               marker=dict(color=color, line=dict(width=0), cornerradius=4),
                               hovertemplate="%{y}<br>%{x:,.3f}<extra></extra>"))
    else:
        fig = go.Figure(go.Bar(x=df[x], y=df[y], marker=dict(color=color, line=dict(width=0), cornerradius=4)))
    fig.update_layout(barmode="group")
    return _style(fig, title, height)


def percentage_bar_chart(df: pd.DataFrame, category: str, value: str,
                         title: str, height: int = 320) -> go.Figure:
    """Horizontal rate comparison with percent ticks and readable hover values."""
    p = _palette()
    fig = go.Figure(go.Bar(
        x=df[value], y=df[category], orientation="h",
        marker=dict(color=p["teal"], line=dict(width=0), cornerradius=4),
        hovertemplate="%{y}<br>%{x:.1%}<extra></extra>",
    ))
    fig.update_xaxes(tickformat=".0%", title="Share 30+ days overdue")
    fig.update_layout(yaxis=dict(autorange="reversed"))
    return _style(fig, title, height)


def bucket_distribution_chart(bucket_df: pd.DataFrame, exposure_col: bool = True,
                             height: int = 340) -> go.Figure:
    """Grouped bar: accounts and exposure by DPD bucket."""
    fig = go.Figure()
    p = _palette()
    bucket_palette = {f"B{i}": p[f"risk{i}"] for i in range(5)}
    fig.add_trace(go.Bar(x=bucket_df["dpd_bucket"], y=bucket_df["accounts"],
                         name="Accounts", marker_color=[bucket_palette.get(b, p["teal"])
                                                        for b in bucket_df["dpd_bucket"]]))
    if exposure_col and "exposure" in bucket_df.columns:
        fig.add_trace(go.Bar(x=bucket_df["dpd_bucket"], y=bucket_df["exposure"] / 1e7,
                             name="Exposure (₹ crore)", marker_color=_palette()["soft"],
                             yaxis="y2"))
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
    fig.update_layout(barmode="group")
    return _style(fig, "DPD bucket distribution", height)


def histogram(x: pd.Series, title: str, nbins: int = 30, height: int = 300,
              threshold: float | None = None) -> go.Figure:
    p = _palette()
    fig = go.Figure(go.Histogram(x=x, nbinsx=nbins, marker_color=p["teal"],
                                 marker_line=dict(color=p["surface"], width=1),
                                 hovertemplate="Risk probability: %{x:.1%}<br>Accounts: %{y}<extra></extra>"))
    if threshold is not None:
        fig.add_vline(x=threshold, line_width=2, line_dash="dash", line_color=p["red"],
                      annotation_text=f"Action threshold {threshold:.0%}",
                      annotation_position="top right", annotation_font_color=p["red"])
    fig = _style(fig, title, height)
    fig.update_xaxes(tickformat=".0%", title="Predicted roll probability")
    return fig


def roc_chart(fpr: list, tpr: list, auc: float) -> go.Figure:
    p = _palette()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines",
                             line=dict(color=p["teal"], width=3, shape="spline", smoothing=.4),
                             name=f"Model (AUC = {auc:.3f})"))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines",
                             line=dict(color=p["line"], width=1.5, dash="dash"),
                             name="Random"))
    fig.update_layout(xaxis_title="False positive rate", yaxis_title="True positive rate")
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    fig = _style(fig, "ROC curve", 320)
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    return fig


def pr_chart(precision: list, recall: list) -> go.Figure:
    p = _palette()
    fig = go.Figure(go.Scatter(x=recall, y=precision, mode="lines",
                               line=dict(color=p["blue"], width=3, shape="spline", smoothing=.35),
                               fill="tozeroy", fillcolor="rgba(82,111,156,0.10)"))
    fig.update_layout(xaxis_title="Recall", yaxis_title="Precision")
    fig = _style(fig, "Precision-recall curve", 320)
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    return fig


def calibration_chart(prob_true: list, prob_pred: list) -> go.Figure:
    p = _palette()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=prob_pred, y=prob_true, mode="lines+markers",
                             line=dict(color=p["teal"], width=3, shape="spline", smoothing=.3),
                             name="Model"))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines",
                             line=dict(color=p["line"], width=1.5, dash="dash"),
                             name="Perfectly calibrated"))
    fig.update_layout(xaxis_title="Mean predicted probability",
                      yaxis_title="Fraction of positives")
    fig = _style(fig, "Calibration plot", 320)
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    return fig


def confusion_heatmap(cm: dict) -> go.Figure:
    p = _palette()
    z = [[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]]
    fig = go.Figure(go.Heatmap(
        z=z, x=["Predicted 0", "Predicted 1"], y=["Actual 0", "Actual 1"],
        text=[[f"TN {cm['tn']}", f"FP {cm['fp']}"], [f"FN {cm['fn']}", f"TP {cm['tp']}"]],
        texttemplate="%{text}", textfont=dict(color=p["title"]),
        colorscale=[[0, p["soft"]], [1, p["teal"]]],
        showscale=False,
    ))
    return _style(fig, "Confusion matrix", 300)


def shap_bar(importance: pd.DataFrame, top_n: int = 15, title: str = "Feature importance (SHAP)") -> go.Figure:
    p = _palette()
    d = importance.head(top_n).iloc[::-1]
    fig = go.Figure(go.Bar(x=d["mean_abs_shap"], y=d["feature"], orientation="h",
                           marker=dict(color=p["blue"], line=dict(width=0), cornerradius=4),
                           hovertemplate="%{y}<br>Mean |SHAP|: %{x:.4f}<extra></extra>"))
    fig.update_layout(xaxis_title="Mean |SHAP value|")
    return _style(fig, title, 360)


def psi_chart(psi_df: pd.DataFrame) -> go.Figure:
    p = _palette()
    colors = [p["teal"] if b == "Stable" else p["amber"] if b == "Warning"
              else p["red"] for b in psi_df["band"]]
    fig = go.Figure(go.Bar(x=psi_df["period"], y=psi_df["psi"], marker_color=colors))
    fig.add_hline(y=0.10, line_dash="dash", line_color=p["amber"],
                  annotation_text="warning 0.10")
    fig.add_hline(y=0.25, line_dash="dash", line_color=p["red"],
                  annotation_text="alert 0.25")
    fig.update_layout(xaxis_title="Period", yaxis_title="PSI")
    return _style(fig, "Population Stability Index", 320)
