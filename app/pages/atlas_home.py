"""Interactive, animated chapter map for the Risk Atlas landing screen."""
from __future__ import annotations

from collections.abc import Callable

import plotly.graph_objects as go
import streamlit as st

from app.components import charts
from app.services import data_service as ds
from src.metrics import financial as fin


CHAPTERS = [
    ("Portfolio Overview", "Overview", "See the portfolio signal and how delinquency is changing."),
    ("Early Warning System", "Early warning", "Find B1 accounts most likely to roll into deeper arrears."),
    ("Collections Workbench", "Collections queue", "Prioritize accounts for the next collections action."),
    ("Account Intelligence", "Account detail", "Trace the signals behind an individual account."),
    ("Model Performance", "Model quality", "Check whether risk scores separate and calibrate well."),
    ("Collections Performance", "Recovery outcomes", "Track recovery and collection performance over time."),
    ("Data & Methodology", "Data & methods", "Review definitions, thresholds, and data coverage."),
]


def navigation_graph(active_loans: int, explored: set[str]) -> go.Figure:
    """Create the visual chapter map; point order matches CHAPTERS."""
    positions = [
        (0.0, 1.38), (.98, .76), (1.42, 0.0), (.98, -.76),
        (-.98, -.76), (-1.42, 0.0), (-.98, .76),
    ]
    node_colors = ["#49D8E8", "#43D5C4", "#F4BF60", "#F16E83", "#AA91FF", "#8075F2", "#43D5C4"]
    titles = ["01<br>PORTFOLIO", "02<br>EARLY WARN", "03<br>QUEUE", "04<br>ACCOUNT",
              "05<br>MODEL", "06<br>OUTCOMES", "07<br>METHODS"]
    node_text = [f"✓ {title}" if chapter[0] in explored else title
                 for title, chapter in zip(titles, CHAPTERS)]
    node_fills = ["#14384A" if chapter[0] in explored else "#0D1C2B" for chapter in CHAPTERS]

    edge_x, edge_y = [], []
    for x, y in positions:
        edge_x.extend([0, x, None])
        edge_y.extend([0, y, None])
    ring_x = [point[0] for point in positions] + [positions[0][0]]
    ring_y = [point[1] for point in positions] + [positions[0][1]]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=ring_x, y=ring_y, mode="lines", hoverinfo="skip", showlegend=False,
        line=dict(color="rgba(73,216,232,.32)", width=1, dash="dot"),
    ))
    fig.add_trace(go.Scatter(
        x=edge_x, y=edge_y, mode="lines", hoverinfo="skip", showlegend=False,
        line=dict(color="rgba(73,216,232,.38)", width=1.15),
    ))
    fig.add_trace(go.Scatter(
        x=[x for x, _ in positions], y=[y for _, y in positions],
        mode="markers+text", text=node_text,
        textposition="middle center", textfont=dict(size=9, color="#EAFBFF", family="Inter, sans-serif"),
        customdata=[[title, summary] for title, _, summary in CHAPTERS],
        marker=dict(size=54, color=node_fills, line=dict(width=2.2, color=node_colors)),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br><i>Click to open</i><extra></extra>",
        showlegend=False,
    ))
    fig.add_trace(go.Scatter(
        x=[0], y=[0], mode="markers+text", text=[f"{active_loans:,}<br>LOANS"],
        textposition="middle center", textfont=dict(size=11, color="#EAFBFF", family="Inter, sans-serif"),
        marker=dict(size=77, color="#122B3E", line=dict(width=2.6, color="#49D8E8")),
        hovertemplate="<b>One shared portfolio</b><br>Seven views, one source of truth<extra></extra>",
        showlegend=False,
    ))

    # Fine grid and focus rings give the network a technical frame without obscuring data.
    for step in range(-6, 7):
        value = step * .4
        fig.add_shape(type="line", x0=value, x1=value, y0=-1.8, y1=1.8,
                      line=dict(color="rgba(97,157,186,.075)", width=1), layer="below")
    for step in range(-4, 5):
        value = step * .4
        fig.add_shape(type="line", x0=-2.25, x1=2.25, y0=value, y1=value,
                      line=dict(color="rgba(97,157,186,.075)", width=1), layer="below")
    for radius in (.47, .7):
        fig.add_shape(type="circle", x0=-radius, x1=radius, y0=-radius, y1=radius,
                      line=dict(color="rgba(73,216,232,.20)", width=1), fillcolor="rgba(0,0,0,0)", layer="below")
    fig.update_layout(
        height=430, margin=dict(l=16, r=16, t=8, b=8),
        paper_bgcolor="#08121F", plot_bgcolor="#08121F",
        font=dict(family="Inter, sans-serif", color="#EAF6FB"),
        xaxis=dict(visible=False, range=[-1.7, 1.7], fixedrange=True),
        yaxis=dict(visible=False, range=[-1.9, 1.9], fixedrange=True),
        hoverlabel=dict(bgcolor="#102337", bordercolor="#49D8E8",
                        font=dict(color="#EAF6FB", size=12)),
        transition=dict(duration=800, easing="cubic-in-out"),
        clickmode="event+select", dragmode=False,
    )
    return fig


def render(on_select: Callable[[], None]) -> None:
    """Render the full-screen chapter map and accessible route buttons."""
    snapshots = ds.load_snapshots()
    dates = sorted(snapshots["snapshot_date"].dt.strftime("%Y-%m-%d").unique())
    as_of = dates[-1]
    gross = fin.gross_portfolio(ds.get_db(), as_of)
    par30 = fin.par_metrics(ds.get_db(), as_of)["par30"]
    explored = set(st.session_state.get("explored_pages", []))

    with st.container(key="atlas-home-console"):
        hero, map_col = st.columns([.82, 1.4], vertical_alignment="center")
        with hero:
            st.markdown(
                '<div class="atlas-kicker"><span class="atlas-pulse"></span> RISK SIGNAL NETWORK · PORTFOLIO ATLAS</div>'
                '<h1 class="atlas-cover-title">Trace the risk.<br><em>Follow each signal.</em></h1>'
                '<p class="atlas-cover-copy">Seven connected views of delinquency, early warning, accounts, models, and collections.</p>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="atlas-cover-stat"><strong>{gross["active_accounts"]:,}</strong>'
                f'<span>ACTIVE LOANS</span><i></i><strong class="atlas-stat-accent">{par30:.1%}</strong>'
                '<span>30+ DAYS PAST DUE</span></div>',
                unsafe_allow_html=True,
            )
            st.markdown(f'<div class="atlas-asof">PORTFOLIO SNAPSHOT / {as_of[:7]}</div>', unsafe_allow_html=True)

        with map_col:
            st.markdown('<div class="atlas-map-instruction"><span>NETWORK MAP</span><span>CLICK A NODE TO OPEN · HOVER FOR DETAILS</span></div>',
                        unsafe_allow_html=True)
            progress = len(explored.intersection(page for page, _, _ in CHAPTERS))
            st.markdown(
                f'<div class="atlas-map-progress"><span>CHANNELS EXPLORED <b>{progress:02d} / 07</b></span>'
                f'<div><i style="width:{progress / len(CHAPTERS) * 100:.1f}%"></i></div></div>',
                unsafe_allow_html=True,
            )
            with st.container(key="atlas-navigation-map"):
                st.plotly_chart(
                    navigation_graph(gross["active_accounts"], explored), width="stretch", config=charts.plot_config(),
                    key="atlas-navigation-graph", on_select=on_select, selection_mode="points",
                    alt="Interactive cybersecurity-inspired network map: seven numbered analysis nodes connect to the shared loan portfolio. Each node shows the contents of its chapter. Click a node to open that analysis; hover for its full description.",
                )

    _render_chapter_explorer(explored)


def _render_chapter_explorer(explored: set[str]) -> None:
    """Scroll destination: a compact, game-like index of all chapter routes."""
    accents = ["#49D8E8", "#43D5C4", "#F4BF60", "#F16E83", "#AA91FF", "#8075F2", "#43D5C4"]
    with st.container(key="atlas-chapter-explorer"):
        st.markdown(
            '<div class="atlas-explorer-heading">'
            '<div><span>FIELD GUIDE / 07 SIGNALS</span>'
            '<h2>Choose a thread to follow.</h2>'
            '<p>Each channel reveals a different part of the portfolio story.</p></div>'
            '<b>SCROLL TO EXPLORE ↓</b></div>', unsafe_allow_html=True,
        )
        columns = st.columns(3, gap="small")
        for index, (title, short, summary) in enumerate(CHAPTERS):
            visited = title in explored
            with columns[index % 3]:
                with st.container(key=f"atlas-route-card-{index + 1}"):
                    st.markdown(
                        f'<div class="atlas-route-copy" style="--route-accent:{accents[index]}">'
                        f'<div class="atlas-route-meta"><span>NODE {index + 1:02d}</span>'
                        f'<span>{"CLEARED ✓" if visited else "AVAILABLE ↗"}</span></div>'
                        f'<h3>{title}</h3><p>{summary}</p></div>', unsafe_allow_html=True,
                    )
                    st.button(
                        f"OPEN {short.upper()}  ↗", key=f"atlas-route-open-{index + 1}",
                        help=f"Open {title}. {summary}", on_click=_open_chapter, args=(title,),
                        type="primary", use_container_width=True,
                    )


def _open_chapter(page: str) -> None:
    st.session_state["page_choice"] = page

