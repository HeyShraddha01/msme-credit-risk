"""MSME Credit Risk & Collections Intelligence Platform — Streamlit dashboard."""
from __future__ import annotations

import sys
from pathlib import Path

# Streamlit Cloud can launch this file with the app directory as its import
# root. Add the repository root explicitly so `app.*` and `src.*` imports
# resolve the same way as they do when launched from the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from app.styles import theme
from app.services import data_service as ds
from app.pages import (overview, early_warning, workbench, account,
                       model_perf, collections_perf, methodology, atlas_home)

st.set_page_config(
    page_title="MSME Credit Risk & Collections Intelligence",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.session_state.setdefault("ui_theme", "Dark")
theme.inject_css()

ATLAS_HOME = "Atlas Home"

PAGES = {
    "Portfolio Overview": overview.render,
    "Early Warning System": early_warning.render,
    "Collections Workbench": workbench.render,
    "Account Intelligence": account.render,
    "Model Performance": model_perf.render,
    "Collections Performance": collections_perf.render,
    "Data & Methodology": methodology.render,
}

CHAPTER_TILE_META = {
    "Portfolio Overview": ("01", "PORTFOLIO SIGNAL", "Trend, exposure & delinquency"),
    "Early Warning System": ("02", "EARLY WARNING", "Accounts at risk of rolling forward"),
    "Collections Workbench": ("03", "COLLECTIONS QUEUE", "Priorities and next actions"),
    "Account Intelligence": ("04", "ACCOUNT DETAIL", "Signals behind one borrower"),
    "Model Performance": ("05", "MODEL QUALITY", "Separation, calibration & drift"),
    "Collections Performance": ("06", "RECOVERY OUTCOMES", "Recovery and collection rates"),
    "Data & Methodology": ("07", "DATA & METHODS", "Definitions and data coverage"),
}

def render_top_navigation(current_page: str) -> None:
    """Render the identity/theme bar and a single return-to-map action."""
    with st.container(key="top-navigation"):
        brand_col, theme_col = st.columns([5.5, 2.5], vertical_alignment="center")
        with brand_col:
            st.markdown(
                '<div class="top-brand"><span class="brand-spark" aria-hidden="true"><i></i></span>'
                '<span>MSME <b>RISK ATLAS</b></span>'
                '<small>DECISION SUPPORT · SYNTHETIC PORTFOLIO</small></div>',
                unsafe_allow_html=True,
            )
        with theme_col:
            with st.container(key="appearance-control"):
                st.radio("Appearance", ["Light", "Dark"], horizontal=True,
                         key="ui_theme", label_visibility="collapsed")
        if current_page != ATLAS_HOME:
            action_col, context_col = st.columns([1.2, 4.8], vertical_alignment="center")
            with action_col:
                st.button("← NETWORK MAP", key="return-atlas-map", on_click=_return_home,
                          type="secondary")
            with context_col:
                st.markdown(f'<div class="current-channel">ACTIVE CHANNEL / {current_page.upper()}</div>',
                            unsafe_allow_html=True)


def main() -> None:
    # Keep the theme selector above the page render so all charts inherit it.
    st.session_state.setdefault("ui_theme", "Dark")
    st.session_state.setdefault("risk_threshold", 0.35)
    st.session_state.setdefault("page_choice", ATLAS_HOME)
    choice = st.session_state.get("page_choice", ATLAS_HOME)
    if choice not in PAGES and choice != ATLAS_HOME:
        choice = ATLAS_HOME
        st.session_state["page_choice"] = ATLAS_HOME
    render_top_navigation(choice)
    st.session_state["active_page"] = choice

    try:
        with st.spinner("Loading data ..."):
            ds.ensure_database()
            if choice not in (ATLAS_HOME, "Collections Performance"):
                ds.ensure_model_artifacts()
            if choice == ATLAS_HOME:
                atlas_home.render(_navigate_from_atlas_node)
            else:
                explored = st.session_state.setdefault("explored_pages", [])
                if choice not in explored:
                    explored.append(choice)
                render_chapter_jump_tiles(choice)
                PAGES[choice]()
    except FileNotFoundError as e:
        st.error(str(e))
        st.info("Run the pipeline first: `python run.py setup` then `python run.py train`.")
    except Exception as e:  # noqa: BLE001 — surface any error clearly
        st.error(f"An error occurred: {e}")


def _navigate_from_atlas_node() -> None:
    """Open the chapter represented by a selected Plotly node."""
    state = st.session_state.get("atlas-navigation-graph", {})
    selection = state.get("selection", {}) if isinstance(state, dict) else {}
    for point in selection.get("points", []):
        if point.get("curve_number") == 2:
            index = point.get("point_number", -1)
            pages = list(PAGES)
            if isinstance(index, int) and 0 <= index < len(pages):
                st.session_state["page_choice"] = pages[index]
                return


def _return_home() -> None:
    st.session_state["page_choice"] = ATLAS_HOME


def render_chapter_jump_tiles(current_page: str) -> None:
    """Compact, animated route tiles for jumping between analysis chapters."""
    destinations = [page for page in PAGES if page != current_page]
    with st.container(key="chapter-jumps"):
        st.markdown(
            '<div class="chapter-jump-heading"><strong>CHAPTER SELECT</strong>'
            '<span>Choose your next signal</span></div>', unsafe_allow_html=True,
        )
        columns = st.columns(3, gap="small")
        for index, page in enumerate(destinations):
            number, label, summary = CHAPTER_TILE_META[page]
            with columns[index % len(columns)]:
                st.button(
                    f"{number}  /  {label}  ↗",
                    key=f"chapter-jump-{current_page}-{page}",
                    help=f"Open {page}",
                    on_click=_open_chapter,
                    args=(page,),
                    type="primary",
                    use_container_width=True,
                )


def _open_chapter(page: str) -> None:
    st.session_state["page_choice"] = page


if __name__ == "__main__":
    main()
