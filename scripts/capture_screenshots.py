"""Capture screenshots of each dashboard page using Playwright (headless Chromium).

Requires a running Streamlit server on localhost:8501 and Playwright Chromium
(`pip install playwright && playwright install chromium`).
Usage: python scripts/capture_screenshots.py
"""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:8501"
OUT_DIR = Path(__file__).resolve().parent.parent / "screenshots" / "full-page"

PAGES = [
    "Atlas Home",
    "Portfolio Overview",
    "Early Warning System",
    "Collections Workbench",
    "Account Intelligence",
    "Model Performance",
    "Collections Performance",
    "Data & Methodology",
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1500, "height": 1050})
        page.goto(BASE_URL, wait_until="domcontentloaded")
        page.locator(".top-brand").wait_for(timeout=30000)
        page.wait_for_timeout(4000)

        for name in PAGES:
            if name == "Atlas Home":
                if page.get_by_role("button", name="NETWORK MAP").count():
                    page.get_by_role("button", name="NETWORK MAP").click()
            else:
                if page.get_by_role("button", name="NETWORK MAP").count():
                    page.get_by_role("button", name="NETWORK MAP").click()
                node_index = PAGES.index(name) - 1
                page.locator(".st-key-atlas-navigation-map .js-plotly-plot .scatterlayer .trace") \
                    .nth(2).locator("path.point").nth(node_index).click()
            page.wait_for_timeout(3500)
            fname = OUT_DIR / f"{name.lower().replace(' ', '_').replace('&', 'and')}.png"
            page.screenshot(path=str(fname), full_page=True, animations="disabled")
            print(f"saved {fname}")

        page.get_by_role("button", name="NETWORK MAP").click()
        page.locator(".st-key-appearance-control label", has_text="Dark").click()
        page.locator(".st-key-atlas-navigation-map .js-plotly-plot .scatterlayer .trace") \
            .nth(2).locator("path.point").nth(0).click()
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT_DIR / "portfolio_overview_dark.png"),
                        full_page=True, animations="disabled")
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(1000)
        page.screenshot(path=str(OUT_DIR / "portfolio_overview_mobile.png"),
                        full_page=True, animations="disabled")

        browser.close()


if __name__ == "__main__":
    main()
