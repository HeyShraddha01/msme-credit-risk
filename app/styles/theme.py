"""Shared visual system for the Streamlit dashboard."""
from __future__ import annotations

import streamlit as st

COLORS = {
    "navy": "#17324D", "navy_dark": "#10263B", "navy_light": "#254762",
    "bg": "#F5F7F8", "card": "#FFFFFF", "teal": "#16877D",
    "teal_dark": "#11675F", "amber": "#B87512", "red": "#B83F45",
    "text": "#243746", "muted": "#607382", "border": "#DCE4E8", "blue": "#486A91",
}
PRIORITY_COLORS = {"Critical": "#B83F45", "High": "#B87512", "Medium": "#486A91", "Low": "#607382"}
BUCKET_COLORS = {"B0": "#16877D", "B1": "#B87512", "B2": "#CA861E", "B3": "#B96836", "B4": "#B83F45"}

CSS = """
<style>
:root, .stApp { --page:#F2F6F7; --surface:#FFFFFF; --surface-2:#E8F0F3; --text:#203541; --muted:#526975; --border:#D2DFE5; --accent:#B13B52; --heading:#152A37; --signal:#076D83; --signal-bright:#087E98; --coral:#B13B52; --gold:#825800; --violet:#6652CC; --cyan:#076D83; --button-text:#FFFFFF; --risk0:#06746D; --risk1:#5F7100; --risk2:#805600; --risk3:#A83A23; --risk4:#AE3037; --band1:#197660; --band2:#667300; --band3:#8F5200; --band4:#AC4140; }
.stApp:has([data-theme="dark"]) { --page:#090F1C; --surface:#101A2A; --surface-2:#14263A; --text:#EAF6FB; --muted:#A9C0CF; --border:#284156; --accent:#F17894; --heading:#F5FAFF; --signal:#3DCDE7; --signal-bright:#5FDDF5; --coral:#FF748A; --gold:#FFD166; --violet:#A58BFF; --cyan:#51D9EA; --button-text:#061521; --risk0:#3BE0AA; --risk1:#FFD166; --risk2:#FFA65C; --risk3:#FF7D83; --risk4:#F274A2; --band1:#48A88F; --band2:#B7B85D; --band3:#E49B4D; --band4:#DE6661; }
.stApp:has([data-theme="dark"]) [data-testid="stAppViewContainer"] { background:radial-gradient(ellipse at 94% 12%,rgba(15,122,157,.14),transparent 34%),radial-gradient(ellipse at 4% 92%,rgba(106,77,181,.1),transparent 38%),var(--page); color:var(--text); }
.stApp { background:var(--page); color:var(--text); transition:background-color .18s ease,color .18s ease; }
[data-testid="stHeader"] { background:var(--page); }
.block-container { padding:2rem clamp(1rem,2.5vw,2.2rem) 3rem; max-width:1600px; }
[data-testid="stSidebar"] { display:none !important; }
[data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display:none !important; }
[data-testid="stSidebar"] * { color:#E3EBF0; }
[data-testid="stSidebar"] [role="radiogroup"] { gap:.28rem; }
[data-testid="stSidebar"] [role="radiogroup"] label { padding:.55rem .7rem; border-radius:8px; transition:background .16s ease; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background:#254762; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background:#254762; box-shadow:inset 3px 0 #58C0B1; }
[data-testid="stSidebar"] [role="radiogroup"] label p { color:#E3EBF0 !important; }
.app-title { font-size:1.1rem; font-weight:750; color:#fff; line-height:1.35; margin:1.2rem 0 .5rem; padding-bottom:.9rem; border-bottom:1px solid #465046; }
.app-subtitle { font-size:.78rem; color:#B6C7D2; line-height:1.55; margin:0 0 1.4rem; }
.explorer-label { display:flex; align-items:center; justify-content:space-between; gap:.5rem; margin:1.25rem 0 .2rem; color:#9EB2B8; font-size:.62rem; font-weight:750; letter-spacing:.14em; }
.explorer-label strong { color:#63D9C7; font-variant-numeric:tabular-nums; font-size:.78rem; letter-spacing:.04em; }
.explorer-label i { color:#9EB2B8; font-style:normal; font-weight:500; }
[data-testid="stSidebar"] [data-testid="stProgress"] { margin:.05rem 0 .25rem; }
[data-testid="stSidebar"] [data-testid="stProgress"] > div { background:#34413C; }
[data-testid="stSidebar"] [data-testid="stProgress"] > div > div { background:linear-gradient(90deg,#278E84,#63D9C7); }
[data-testid="stSidebar"] [data-testid="stProgress"] p { color:#AFC1C5 !important; font-size:.66rem; letter-spacing:.04em; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#AFC1C5 !important; font-size:.68rem; line-height:1.4; }
.page-title { font-family:Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; font-size:clamp(2.05rem,3.5vw,3rem); font-weight:780; letter-spacing:-.045em; color:var(--heading); margin:0 0 .45rem; }
.page-sub { color:var(--muted); font-size:1.02rem; line-height:1.65; margin:0 0 1.8rem; max-width:740px; }
.section-title { font-size:.75rem; font-weight:750; color:var(--muted); text-transform:uppercase; letter-spacing:.12em; margin:2.35rem 0 .85rem; border-bottom:1px solid var(--border); padding-bottom:.65rem; }
.kpi-row { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:0; margin:.6rem 0 1.2rem; border-top:1px solid var(--border); border-bottom:1px solid var(--border); background:transparent; }
.kpi-count-3 { grid-template-columns:repeat(3,minmax(0,1fr)); }
.kpi-count-4 { grid-template-columns:repeat(4,minmax(0,1fr)); }
.kpi-count-5 { grid-template-columns:repeat(5,minmax(0,1fr)); }
.kpi-card { background:transparent; border:0; border-radius:0; padding:1rem 1rem 1rem 0; box-shadow:none; min-width:0; border-right:1px solid var(--border); }
.kpi-card:not(:first-child) { padding-left:1rem; }
.kpi-card:last-child { border-right:0; }
.kpi-label { font-size:.68rem; color:var(--muted); text-transform:uppercase; letter-spacing:.07em; line-height:1.35; }
.kpi-value { font-family:Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; font-size:clamp(1.1rem,1.45vw,1.45rem); font-weight:760; color:var(--heading); line-height:1.3; white-space:normal; overflow-wrap:anywhere; letter-spacing:-.035em; font-variant-numeric:tabular-nums; }
.kpi-sub { font-size:.73rem; color:var(--muted); line-height:1.4; }
.badge { display:inline-block; padding:.18rem .55rem; border-radius:999px; font-size:.72rem; font-weight:700; color:#fff; }
.badge-critical { background:#B83F45; }.badge-high { background:#925600; }.badge-medium { background:#486A91; }.badge-low { background:#607382; }
.insight-box { background:var(--surface); border:1px solid var(--border); border-left:3px solid var(--accent); padding:.8rem 1rem; margin:.5rem 0; border-radius:8px; font-size:.9rem; line-height:1.55; }
.narrative-note { display:grid; grid-template-columns:9rem 1fr; gap:1rem; align-items:start; margin:1rem 0 1.4rem; padding:.95rem 1rem; background:var(--surface-2); border-left:3px solid var(--accent); }
.narrative-note span { color:var(--accent); text-transform:uppercase; letter-spacing:.1em; font-weight:750; font-size:.68rem; padding-top:.15rem; }
.narrative-note p { color:var(--text); margin:0; line-height:1.55; max-width:75ch; }
[data-testid="stDataFrame"], [data-testid="stTable"] { border:1px solid var(--border); border-radius:8px; overflow:auto; max-width:100%; color:var(--text); }
[data-testid="stDataFrame"] [role="grid"] { min-width:760px; }
[data-testid="stPlotlyChart"] { background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:.4rem .4rem 0; overflow:hidden; transition:border-color .16s ease,box-shadow .16s ease; }
[data-testid="stPlotlyChart"]:hover { border-color:color-mix(in srgb,var(--signal) 52%,var(--border)); box-shadow:0 8px 24px rgba(14,33,38,.08); }
.stApp:has([data-theme="dark"]) [data-testid="stPlotlyChart"] { border-color:#2D5369; background:linear-gradient(145deg,rgba(18,45,67,.72),rgba(14,25,43,.96)); box-shadow:inset 0 1px rgba(122,220,244,.06); }
.stApp:has([data-theme="dark"]) [data-testid="stPlotlyChart"]:hover { border-color:#48C7E1; box-shadow:0 8px 26px rgba(36,178,218,.12),inset 0 1px rgba(122,220,244,.1); }
[data-testid="stHorizontalBlock"] { gap:1rem; }
[data-testid="stSelectbox"] label, [data-testid="stMultiSelect"] label, [data-testid="stSlider"] label,
[data-testid="stTextInput"] label, [data-testid="stRadio"] label, [data-testid="stCheckbox"] label,
[data-testid="stNumberInput"] label, [data-testid="stDateInput"] label { font-weight:650; color:var(--heading) !important; }
.stApp:has([data-theme="dark"]) [data-testid="stWidgetLabel"] p,
.stApp:has([data-theme="dark"]) [data-testid="stMarkdownContainer"] p,
.stApp:has([data-theme="dark"]) [data-testid="stRadio"] label,
.stApp:has([data-theme="dark"]) [data-testid="stTextInput"] label { color:var(--text) !important; }
.stApp:has([data-theme="dark"]) input, .stApp:has([data-theme="dark"]) textarea,
.stApp:has([data-theme="dark"]) [data-baseweb="select"] > div,
.stApp:has([data-theme="dark"]) [data-baseweb="input"] > div { background:#26343B !important; color:#F0EEE7 !important; border-color:#52605F !important; }
.stApp:has([data-theme="dark"]) [data-baseweb="select"] span,
.stApp:has([data-theme="dark"]) [data-baseweb="select"] input,
.stApp:has([data-theme="dark"]) [data-baseweb="input"] input { color:#F0EEE7 !important; -webkit-text-fill-color:#F0EEE7 !important; }
.stApp:has([data-theme="dark"]) [data-testid="stRadio"] [role="radio"] + div,
.stApp:has([data-theme="dark"]) [data-testid="stRadio"] p { color:#F0EEE7 !important; }
.stApp:has([data-theme="dark"]) [data-testid="stDataFrame"] { filter:brightness(.84) contrast(1.16); }
.stButton button, .stDownloadButton button { border-radius:8px; font-weight:650; min-height:2.55rem; transition:transform .15s ease,box-shadow .15s ease; }
.stButton button:hover, .stDownloadButton button:hover { transform:translateY(-1px); box-shadow:0 4px 12px rgba(24,48,64,.12); }
input, textarea, [data-baseweb="select"] > div { border-radius:8px !important; }
:focus-visible { outline:3px solid #45AFA2 !important; outline-offset:2px; }
h1,h2,h3 { color:var(--heading); }
[data-testid="stCaptionContainer"], .stMarkdown, label, p { color:inherit; }
.workspace-label { display:flex; align-items:center; justify-content:space-between; gap:1rem; color:var(--muted); font-size:.7rem; font-weight:700; text-transform:uppercase; letter-spacing:.12em; line-height:1.5; margin:.7rem 0 .55rem; padding:.15rem 0; }
.workspace-label > span:first-child:before { content:'●'; color:var(--accent); margin-right:.45rem; }
.chapter-index { flex:none; color:var(--signal); font-size:.64rem; letter-spacing:.1em; }
.chapter-index i { color:var(--muted); font-style:normal; }
.st-key-top-navigation { position:sticky; top:2.75rem; z-index:50; margin:0 0 .7rem; padding:.65rem 0 .5rem; background:var(--page); border-bottom:1px solid var(--border); }
.top-brand { display:flex; align-items:center; gap:.6rem; min-height:2.2rem; color:var(--heading); font-size:.86rem; font-weight:750; letter-spacing:.08em; }
.top-brand b { color:var(--signal); }
.top-brand small { margin-left:.55rem; color:var(--muted); font-size:.58rem; letter-spacing:.12em; font-weight:650; }
.brand-spark { position:relative; display:inline-grid; place-items:center; width:1.8rem; height:1.8rem; border:1px solid color-mix(in srgb,var(--accent) 48%,var(--border)); border-radius:50%; background:radial-gradient(circle at 50% 50%,color-mix(in srgb,var(--accent) 12%,transparent),transparent 70%); }
.brand-spark:before,.brand-spark:after { content:''; position:absolute; background:var(--accent); border-radius:2px; }
.brand-spark:before { width:1px; height:1.05rem; transform:rotate(45deg); }
.brand-spark:after { width:1px; height:1.05rem; transform:rotate(-45deg); }
.brand-spark i { z-index:1; width:.35rem; height:.35rem; background:var(--signal); border:2px solid var(--page); border-radius:50%; }
.st-key-top-navigation [data-testid="stRadio"] { margin:0; }
.st-key-top-navigation [data-testid="stRadio"] [role="radiogroup"] { display:flex; flex-wrap:nowrap; gap:.35rem; width:100%; overflow-x:auto; padding:.28rem .15rem .42rem; scrollbar-width:thin; }
.st-key-top-navigation [data-testid="stRadio"] label { flex:0 0 auto; min-height:2rem; padding:.34rem .62rem; border:1px solid var(--border); border-radius:999px; background:var(--surface); transition:background-color .16s ease,border-color .16s ease,transform .16s ease; }
.st-key-top-navigation [data-testid="stRadio"] label:hover { transform:translateY(-1px); border-color:var(--signal); }
.st-key-top-navigation [data-testid="stRadio"] label:has(input:checked) { background:var(--surface-2); border-color:var(--signal); box-shadow:inset 0 -2px var(--signal); }
.st-key-top-navigation [data-testid="stRadio"] label p { color:var(--text) !important; font-size:.74rem; font-weight:650; white-space:nowrap; }
.st-key-appearance-control { display:flex; justify-content:flex-end; }
.st-key-appearance-control [role="radiogroup"] { gap:.2rem !important; overflow:visible !important; padding:.1rem !important; }
.st-key-appearance-control label { padding:.28rem .48rem !important; min-height:1.85rem !important; }
.st-key-appearance-control label p { font-size:.68rem !important; }
.st-key-appearance-control label:has(input:checked) { background:color-mix(in srgb,var(--signal) 12%,var(--surface)) !important; border-color:var(--signal) !important; box-shadow:inset 0 -2px var(--signal) !important; }
.journey-status { display:flex; align-items:center; gap:.8rem; color:var(--muted); }
.journey-status > div:first-child { display:flex; align-items:center; gap:.45rem; white-space:nowrap; }
.journey-status span { font-size:.57rem; letter-spacing:.13em; font-weight:800; }
.journey-status b { color:var(--signal); font-size:.72rem; font-variant-numeric:tabular-nums; }
.journey-status b i { color:var(--muted); font-style:normal; font-weight:500; }
.journey-track { width:min(12rem,24vw); height:.25rem; background:var(--border); border-radius:99px; overflow:hidden; }
.journey-track i { display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,var(--signal),var(--cyan),var(--coral)); transition:width .3s ease; }
.next-chapter { text-align:right; color:var(--muted); font-size:.64rem; letter-spacing:.08em; }
.next-chapter b { margin-left:.4rem; color:var(--signal); font-size:.7rem; letter-spacing:0; }
[class*="st-key-story-frame-"] { min-height:calc(100svh - 12rem); display:flex; flex-direction:column; justify-content:flex-start; padding:clamp(.7rem,1.4vw,1.25rem) clamp(.25rem,1vw,.8rem) clamp(1.5rem,3vh,2.4rem); border-bottom:1px solid var(--border); scroll-margin-top:8.5rem; scroll-snap-align:start; }
.st-key-story-frame-1 { min-height:0; padding-top:.35rem; }
.story-step { max-width:56rem; margin:0 0 1.3rem; }
.story-step > span { display:block; margin-bottom:.55rem; color:var(--signal); font-size:.65rem; font-weight:800; letter-spacing:.16em; text-transform:uppercase; }
.story-step h2 { margin:0 0 .55rem; color:var(--heading); font-size:clamp(1.65rem,3.5vw,2.8rem); line-height:1.08; letter-spacing:-.045em; }
.story-step p { max-width:70ch; margin:0; color:var(--muted); font-size:clamp(.95rem,1.35vw,1.13rem); line-height:1.55; }
.story-headline { max-width:26ch; margin:0 0 .55rem; font-family:Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; font-size:clamp(2.45rem,5.6vw,4.8rem); font-weight:820; line-height:1.01; letter-spacing:-.065em; color:var(--heading); }
.story-headline em { color:var(--signal); font-style:normal; }
.story-project-line { max-width:56ch; color:var(--muted); font-size:clamp(1rem,1.5vw,1.2rem); line-height:1.55; }
.story-meta { display:flex; align-items:center; gap:.55rem; margin-bottom:.5rem; color:var(--signal); font-size:.64rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; }
.story-meta-mark { display:inline-grid; place-items:center; width:1.45rem; height:1.45rem; border:1px solid var(--signal); border-radius:50%; font-size:.55rem; letter-spacing:0; }
.chart-story { margin:.35rem 0 0; padding:.6rem .75rem; border-left:2px solid var(--signal); color:var(--muted); font-size:.8rem; line-height:1.45; }
.story-route-hint { display:flex; justify-content:space-between; gap:1rem; color:var(--muted); margin:.7rem 0 .1rem; font-size:.61rem; font-weight:700; letter-spacing:.09em; }
.story-route-hint span:last-child { color:var(--signal); font-weight:600; letter-spacing:.015em; }
.threshold-key, .probability-key { margin:.8rem 0 1rem; padding:.85rem 1rem; background:var(--surface-2); border:1px solid var(--border); border-radius:12px; }
.threshold-gradient { height:.45rem; margin:0 .3rem .7rem; border-radius:999px; background:linear-gradient(90deg,var(--risk0) 0%,var(--risk1) 25%,var(--risk2) 50%,var(--risk3) 75%,var(--risk4) 100%); }
.threshold-items, .probability-bands { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:.45rem; }
.threshold-item, .probability-band { display:flex; flex-direction:column; gap:.1rem; min-width:0; }
.threshold-item b, .probability-band b { color:var(--heading); font-size:.75rem; }
.threshold-item span, .probability-band span { color:var(--text); font-size:.72rem; font-variant-numeric:tabular-nums; }
.threshold-item small, .probability-band small { color:var(--muted); font-size:.62rem; line-height:1.3; }
.threshold-b0 b { color:var(--risk0); }.threshold-b1 b { color:var(--risk1); }.threshold-b2 b { color:var(--risk2); }.threshold-b3 b { color:var(--risk3); }.threshold-b4 b { color:var(--risk4); }
.probability-current { display:flex; justify-content:space-between; align-items:center; margin-bottom:.65rem; color:var(--muted); font-size:.68rem; text-transform:uppercase; letter-spacing:.1em; }
.probability-current b { color:var(--signal); font-size:1rem; }
.probability-bands { grid-template-columns:repeat(4,minmax(0,1fr)); }
.band-1 b { color:var(--band1); }.band-2 b { color:var(--band2); }.band-3 b { color:var(--band3); }.band-4 b { color:var(--band4); }
.story-metric { padding:.8rem 0; border-top:1px solid var(--border); }
.story-metric strong { display:block; color:var(--heading); font-family:Inter, sans-serif; font-size:clamp(1.5rem,2.2vw,2.1rem); font-weight:780; font-variant-numeric:tabular-nums; letter-spacing:-.05em; }
.story-metric span { color:var(--muted); font-size:.72rem; }
.story-focus { padding:1rem 1.1rem; border:1px solid var(--border); border-radius:14px; background:var(--surface-2); }
.story-focus span { display:block; color:var(--signal); font-size:.62rem; font-weight:800; letter-spacing:.14em; line-height:1.4; }
.story-focus strong { display:block; margin:.2rem 0; color:var(--heading); font-family:Inter, sans-serif; font-size:clamp(2.2rem,5vw,4rem); font-weight:820; line-height:1; font-variant-numeric:tabular-nums; letter-spacing:-.06em; }
.story-focus small { display:block; color:var(--muted); font-size:.77rem; line-height:1.5; }
.story-cta { display:inline-flex; align-items:center; gap:.5rem; margin-top:.75rem; color:var(--signal); font-size:.8rem; font-weight:750; letter-spacing:.04em; }
.atlas-kicker { display:flex; align-items:center; gap:.55rem; color:var(--signal); font-size:.64rem; font-weight:800; letter-spacing:.16em; }
.atlas-pulse { position:relative; width:.52rem; height:.52rem; flex:none; border-radius:50%; background:var(--signal); box-shadow:0 0 10px color-mix(in srgb,var(--signal) 60%,transparent); }
.atlas-pulse:after { content:''; position:absolute; inset:-.22rem; border:1px solid var(--signal); border-radius:50%; animation:atlas-signal-pulse 3.6s ease-out infinite; }
.atlas-cover-title { max-width:10ch; margin:.85rem 0 .75rem; color:var(--heading); font-size:clamp(2.65rem,5.4vw,5rem); font-weight:850; letter-spacing:-.075em; line-height:.99; }
.atlas-cover-title em { color:var(--signal); font-style:normal; }
.atlas-cover-copy { max-width:36ch; color:var(--muted); font-size:clamp(1rem,1.35vw,1.18rem); line-height:1.6; }
.atlas-cover-stat { display:flex; align-items:baseline; flex-wrap:wrap; gap:.35rem .55rem; margin:1.5rem 0 .65rem; }
.atlas-cover-stat strong { color:var(--heading); font-size:clamp(1.35rem,2vw,1.8rem); font-weight:800; letter-spacing:-.055em; font-variant-numeric:tabular-nums; }
.atlas-cover-stat strong.atlas-stat-accent { color:var(--accent); margin-left:.45rem; }
.atlas-cover-stat span { color:var(--muted); font-size:.76rem; }
.atlas-cover-stat i { width:1px; height:1.1rem; margin:0 .25rem; background:var(--border); }
.atlas-asof { color:var(--muted); font-size:.59rem; font-weight:750; letter-spacing:.14em; }
.atlas-map-instruction { display:flex; justify-content:space-between; margin:0 .2rem .35rem; color:var(--muted); font-size:.6rem; font-weight:800; letter-spacing:.14em; }
.atlas-map-instruction span { color:var(--signal); font-size:.8rem; }
.st-key-atlas-navigation-map [data-testid="stPlotlyChart"] { animation:atlas-console-breathe 7s ease-in-out infinite alternate; cursor:pointer; }
.atlas-map-progress { display:flex; align-items:center; gap:.65rem; margin:.05rem .2rem .55rem; color:#91AFC0; font-size:.57rem; font-weight:750; letter-spacing:.12em; }
.atlas-map-progress span { white-space:nowrap; }
.atlas-map-progress b { margin-left:.35rem; color:#56D6E8; font-size:.65rem; font-variant-numeric:tabular-nums; }
.atlas-map-progress > div { flex:1; height:3px; overflow:hidden; border-radius:9px; background:#1A2D3D; }
.atlas-map-progress i { display:block; height:100%; border-radius:inherit; background:linear-gradient(90deg,#43D5C4,#49D8E8,#AA91FF); transition:width .45s ease; }
.current-channel { color:var(--muted); font-size:.61rem; font-weight:750; letter-spacing:.12em; }
@keyframes atlas-signal-pulse { 0% {transform:scale(.7);opacity:.7;} 80%,100% {transform:scale(1.8);opacity:0;} }
@keyframes atlas-console-breathe { from {box-shadow:0 0 10px rgba(61,205,231,.04),inset 0 1px rgba(122,220,244,.04);} to {box-shadow:0 0 25px rgba(61,205,231,.12),inset 0 1px rgba(122,220,244,.1);} }
@media(max-width:900px) { .atlas-cover-title {max-width:13ch;font-size:clamp(2.45rem,7vw,4rem);} .atlas-map-instruction {font-size:.55rem;} }
@media(max-width:760px) { .atlas-cover-title {max-width:12ch;font-size:clamp(2.5rem,10vw,3.8rem);} .atlas-map-progress {font-size:.5rem;} }
@media(prefers-reduced-motion:reduce) { .atlas-pulse:after,.st-key-atlas-navigation-map [data-testid="stPlotlyChart"] {animation:none !important;} }
@media(max-width:1150px) { .kpi-row,.kpi-count-3,.kpi-count-4,.kpi-count-5 {grid-template-columns:repeat(3,minmax(0,1fr));} .kpi-card:nth-child(3n) {border-right:0;} .kpi-card:nth-child(n+4) {border-top:1px solid var(--border);} .kpi-card:nth-child(4) {padding-left:0;} }
@media(max-width:760px) { .block-container {padding:.55rem .85rem 2rem;} .st-key-top-navigation {top:2.75rem; padding:.3rem 0 .2rem;} .st-key-top-navigation [data-testid="stHorizontalBlock"] {gap:.2rem;} .top-brand {font-size:.72rem;} .top-brand small {display:none;} .st-key-top-navigation [data-testid="stRadio"] [role="radiogroup"] {gap:.22rem;} .st-key-top-navigation [data-testid="stRadio"] label {padding:.28rem .5rem;} .st-key-top-navigation [data-testid="stRadio"] label p {font-size:.65rem;} .journey-status {gap:.45rem;} .journey-status span {font-size:.5rem;} .journey-track {width:5rem;} .next-chapter {font-size:.55rem;} .next-chapter b {font-size:.62rem;} [class*="st-key-story-frame-"] {min-height:auto; padding:1.4rem .1rem; scroll-margin-top:8rem; scroll-snap-align:none;} .st-key-story-frame-1 {padding-top:.25rem;} .story-headline {font-size:clamp(2.2rem,10vw,3.5rem);} .story-route-hint {font-size:.52rem;} .threshold-key,.probability-key {padding:.7rem .65rem;} .threshold-items {grid-template-columns:repeat(5,minmax(3.3rem,1fr)); gap:.35rem; overflow-x:auto;} .threshold-item b,.probability-band b {font-size:.68rem;} .threshold-item span,.probability-band span {font-size:.63rem;} .threshold-item small,.probability-band small {font-size:.57rem;} .probability-bands {grid-template-columns:repeat(2,minmax(0,1fr));} .page-title {font-size:2rem;} .section-title {margin-top:1.3rem;} .kpi-row {grid-template-columns:repeat(2,minmax(0,1fr));gap:0;} .kpi-count-3 {grid-template-columns:repeat(2,minmax(0,1fr));} .kpi-card {padding:.75rem .5rem .75rem 0;} .kpi-card:not(:first-child) {padding-left:.65rem;} .kpi-card:nth-child(3n) {border-right:1px solid var(--border);} .kpi-card:nth-child(2n) {border-right:0;} .kpi-card:nth-child(4) {padding-left:.65rem;} .kpi-card:nth-child(n+3) {border-top:1px solid var(--border);} .kpi-count-3 .kpi-card:nth-child(3) {padding-left:0; border-right:0;} .kpi-value {font-size:1.15rem;} .narrative-note {grid-template-columns:1fr;gap:.3rem;} .workspace-label {align-items:flex-start; flex-direction:column; gap:.25rem;} }
@media(max-width:420px) { .st-key-top-navigation [data-testid="stHorizontalBlock"] {align-items:center;} .top-brand {gap:.38rem;font-size:.65rem;letter-spacing:.04em;} .brand-spark {width:1.55rem;height:1.55rem;} .journey-status > div:first-child {display:block;} .journey-status span {display:block;margin-bottom:.12rem;} .journey-track {width:3.5rem;} .next-chapter b {display:block;margin:.15rem 0 0;} }
@media(prefers-reduced-motion:reduce) { *,*::before,*::after {transition:none !important;scroll-behavior:auto !important;} }

/* Explicit button colors prevent Streamlit/BaseWeb defaults from losing contrast. */
.stApp [data-testid="stButton"] > button,.stApp [data-testid="stDownloadButton"] > button { color:var(--text) !important; background:var(--surface-2) !important; border:1px solid var(--border) !important; }
.stApp [data-testid="stButton"] > button[kind="primary"],.stApp [data-testid="stBaseButton-primary"] { color:var(--button-text) !important; background:var(--signal) !important; border-color:var(--signal) !important; }
.stApp:has([data-theme="dark"]) [data-testid="stButton"] > button[kind="primary"],.stApp:has([data-theme="dark"]) [data-testid="stBaseButton-primary"] { color:#11131D !important; }
.stApp [data-testid="stButton"] > button p,.stApp [data-testid="stDownloadButton"] > button p { color:inherit !important; }
.stApp [data-testid="stButton"] > button:disabled { color:var(--muted) !important; opacity:.72; }
.stApp [data-testid="stButton"] > button:hover,.stApp [data-testid="stDownloadButton"] > button:hover { filter:brightness(1.04); }
.stApp [data-testid="stBaseButton-primary"]:focus-visible,.stApp [data-testid="stBaseButton-secondary"]:focus-visible { outline:3px solid var(--gold) !important; outline-offset:2px; }

/* The landing page is a focused security-console view; the rest of the app keeps its selected theme. */
.st-key-atlas-home-console { position:relative; isolation:isolate; overflow:hidden; padding:clamp(1.1rem,2vw,1.8rem); border:1px solid #24445B; border-radius:18px; color:#EAF6FB; background:radial-gradient(ellipse at 83% 34%,rgba(15,100,137,.2),transparent 38%),radial-gradient(ellipse at 9% 90%,rgba(77,55,134,.16),transparent 38%),linear-gradient(140deg,#09111D,#0A1421 58%,#091522); }
.st-key-atlas-home-console:before { content:''; position:absolute; inset:0; z-index:-1; pointer-events:none; opacity:.35; background-image:linear-gradient(rgba(101,157,183,.055) 1px,transparent 1px),linear-gradient(90deg,rgba(101,157,183,.055) 1px,transparent 1px); background-size:36px 36px; mask-image:linear-gradient(90deg,transparent,#000 58%); }
.st-key-atlas-home-console .atlas-cover-title { max-width:18ch; margin:.85rem 0 1rem; color:#F3F8FC; font-size:clamp(2.35rem,4.45vw,4.5rem); line-height:1.03; letter-spacing:-.06em; }
.st-key-atlas-home-console .atlas-cover-title em { color:#52D7E8; text-shadow:0 0 22px rgba(82,215,232,.22); }
.st-key-atlas-home-console .atlas-cover-copy { max-width:36ch; color:#B2C6D2; }
.st-key-atlas-home-console .atlas-cover-stat strong { color:#F1F7FB; }
.st-key-atlas-home-console .atlas-cover-stat strong.atlas-stat-accent { color:#FF8197; }
.st-key-atlas-home-console .atlas-cover-stat span,.st-key-atlas-home-console .atlas-asof { color:#93AEBE; }
.st-key-atlas-home-console .atlas-kicker,.st-key-atlas-home-console .atlas-map-instruction { color:#69D8E7; }
.st-key-atlas-home-console .atlas-map-instruction span { color:#FF8197; }
.st-key-atlas-home-console .atlas-map-progress { color:#91AFC0; }
.st-key-atlas-home-console .atlas-map-progress b { color:#56D6E8; }
.st-key-atlas-navigation-map { position:relative; overflow:hidden; border:1px solid #24445B; border-radius:13px; background:#08121F; }
.st-key-atlas-navigation-map [data-testid="stPlotlyChart"] { border:0; border-radius:13px; background:#08121F; box-shadow:inset 0 0 36px rgba(29,111,151,.12); animation:none; }
.st-key-atlas-navigation-map:after { content:''; position:absolute; z-index:2; top:0; left:0; right:0; height:1px; pointer-events:none; opacity:0; background:linear-gradient(90deg,transparent,#57D7E9 35%,#9C8AFF 68%,transparent); box-shadow:0 0 13px rgba(82,215,232,.55); animation:atlas-scan 10s linear infinite; }
@keyframes atlas-scan { 0% {transform:translateY(0);opacity:0;} 8% {opacity:.8;} 88% {opacity:.55;} 100% {transform:translateY(450px);opacity:0;} }
/* Atlas cover: viewport-fitted on desktop, naturally stacked and scrollable on compact screens. */
@media(min-width:761px) {
  .st-key-atlas-home-console {height:calc(100dvh - 9.5rem); min-height:540px; max-height:820px; padding:clamp(.8rem,1.3vw,1.2rem); display:flex; flex-direction:column; justify-content:center;}
  .st-key-atlas-home-console [data-testid="stHorizontalBlock"] {flex:1; min-height:0; align-items:stretch;}
  .st-key-atlas-home-console [data-testid="column"] {justify-content:center; min-width:0;}
  .st-key-atlas-home-console .atlas-cover-title {font-size:clamp(2.2rem,4vw,4rem); margin:.65rem 0 .75rem;}
  .st-key-atlas-home-console .atlas-cover-copy {font-size:clamp(.94rem,1.25vw,1.08rem); line-height:1.5;}
  .st-key-atlas-home-console .atlas-cover-stat {margin:1rem 0 .5rem; gap:.28rem .4rem;}
  .st-key-atlas-home-console .atlas-cover-stat strong {font-size:clamp(1.2rem,1.8vw,1.55rem);}
  .st-key-atlas-home-console .atlas-cover-stat span {font-size:.68rem;}
  .st-key-atlas-navigation-map [data-testid="stPlotlyChart"] {height:min(55vh,430px) !important;}
}
@media(max-width:1100px) and (min-width:761px) {
  .st-key-atlas-home-console {height:auto; min-height:0;}
  .st-key-atlas-home-console [data-testid="stHorizontalBlock"] {flex:initial;}
  .st-key-atlas-home-console .atlas-cover-title {font-size:clamp(2.3rem,5vw,3.7rem);}
}
@media(max-width:760px) {
  .st-key-atlas-home-console {height:auto; min-height:0; max-height:none; padding:.9rem; border-radius:13px;}
  .st-key-atlas-home-console .atlas-cover-title {max-width:16ch;font-size:clamp(2.3rem,9vw,3.5rem);}
  .st-key-atlas-home-console .atlas-map-instruction {align-items:flex-start; gap:.35rem; flex-direction:column;}
  .st-key-atlas-home-console .atlas-map-instruction span:last-child {font-size:.65rem;}
  .st-key-atlas-navigation-map [data-testid="stPlotlyChart"] {height:390px !important; padding:0;}
  .st-key-top-navigation [data-testid="stButton"] > button {min-height:2.3rem;padding:.35rem .55rem;font-size:.68rem;}
}
@media(max-width:460px) {
  .st-key-atlas-home-console {padding:.7rem;}
  .st-key-atlas-navigation-map [data-testid="stPlotlyChart"] {height:335px !important;}
  .st-key-atlas-home-console .atlas-map-progress {gap:.35rem; font-size:.47rem;}
  .st-key-atlas-home-console .atlas-map-instruction span:last-child {font-size:.58rem; letter-spacing:.08em;}
}
.st-key-chapter-jumps { margin:.35rem 0 1.1rem; padding:.5rem 0 0; border-top:1px solid var(--border); }
.chapter-jump-heading { display:flex; align-items:baseline; justify-content:space-between; gap:.8rem; margin:0 0 .7rem; }
.chapter-jump-heading strong { color:var(--signal); font-size:.65rem; font-weight:850; letter-spacing:.15em; }
.chapter-jump-heading span:last-child { color:var(--muted); font-size:.76rem; }
.st-key-chapter-jumps [data-testid="stHorizontalBlock"] { gap:.55rem; }
.st-key-chapter-jumps [data-testid="stButton"] { height:100%; }
.st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"],.st-key-chapter-jumps [data-testid="stBaseButton-primary"] { width:100%; min-height:2.65rem; height:100%; padding:.5rem .7rem; border-radius:9px; text-align:left; line-height:1.3; font-size:.67rem; font-weight:780; letter-spacing:.045em; color:#EAF6FB !important; -webkit-text-fill-color:#EAF6FB !important; background:linear-gradient(120deg,#13283D,#102033) !important; border:1px solid #2D5067 !important; box-shadow:inset 0 1px rgba(139,224,245,.06); transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease,background .18s ease; }
.stApp:has([data-theme="dark"]) .st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"],.stApp:has([data-theme="dark"]) .st-key-chapter-jumps [data-testid="stBaseButton-primary"] { color:#EAF6FB !important; -webkit-text-fill-color:#EAF6FB !important; background:linear-gradient(120deg,#13283D,#102033) !important; border-color:#2D5067 !important; }
.st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"] *, .st-key-chapter-jumps [data-testid="stBaseButton-primary"] *, .stApp:has([data-theme="dark"]) .st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"] * { color:#EAF6FB !important; -webkit-text-fill-color:#EAF6FB !important; }
.st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"]:hover,.st-key-chapter-jumps [data-testid="stBaseButton-primary"]:hover { transform:translateY(-2px); color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; background:linear-gradient(120deg,#18344B,#142B42) !important; border-color:#49D8E8 !important; box-shadow:0 7px 18px rgba(35,157,190,.16),inset 0 0 0 1px rgba(73,216,232,.2); }
.st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"]:hover *, .st-key-chapter-jumps [data-testid="stBaseButton-primary"]:hover * { color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; }
.st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"]:focus-visible,.st-key-chapter-jumps [data-testid="stBaseButton-primary"]:focus-visible { outline:3px solid var(--signal-bright) !important; outline-offset:3px; }
@media(max-width:760px) {
  .st-key-chapter-jumps [data-testid="stHorizontalBlock"] {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.45rem;}
  .st-key-chapter-jumps [data-testid="column"] {width:auto !important; flex:none !important;}
  .st-key-chapter-jumps [data-testid="stButton"] > button[kind="primary"] {min-height:2.5rem; padding:.45rem .5rem; font-size:.61rem;}
  .chapter-jump-heading {align-items:flex-start; flex-direction:column; gap:.15rem;}
}
@media(prefers-reduced-motion:reduce) { .st-key-chapter-jumps [data-testid="stButton"] > button {transition:none !important;} .st-key-chapter-jumps [data-testid="stButton"] > button:hover {transform:none;} }
.st-key-atlas-chapter-explorer { margin:clamp(2.5rem,6vh,5rem) 0 2rem; padding:1.25rem 0 0; border-top:1px solid var(--border); }
.atlas-explorer-heading { display:flex; align-items:flex-end; justify-content:space-between; gap:1rem; margin:0 0 1.15rem; }
.atlas-explorer-heading > div > span { color:var(--signal); font-size:.65rem; font-weight:850; letter-spacing:.16em; }
.atlas-explorer-heading h2 { margin:.4rem 0 .25rem; color:var(--heading); font-size:clamp(1.65rem,3.3vw,2.5rem); font-weight:820; letter-spacing:-.05em; }
.atlas-explorer-heading p { margin:0; color:var(--muted); font-size:.9rem; }
.atlas-explorer-heading > b { color:var(--muted); font-size:.6rem; letter-spacing:.13em; white-space:nowrap; }
.st-key-atlas-chapter-explorer [data-testid="stHorizontalBlock"] { gap:.65rem; align-items:stretch; }
[class*="st-key-atlas-route-card-"] { position:relative; height:100%; min-height:10.5rem; padding:.85rem .9rem .65rem; overflow:hidden; border:1px solid var(--border); border-radius:12px; background:linear-gradient(145deg,var(--surface),var(--surface-2)); transition:transform .2s ease,border-color .2s ease,box-shadow .2s ease; }
[class*="st-key-atlas-route-card-"]:has(button:hover),[class*="st-key-atlas-route-card-"]:focus-within { transform:translateY(-3px); border-color:color-mix(in srgb,var(--signal) 65%,var(--border)); box-shadow:0 12px 25px rgba(12,35,54,.12); }
.atlas-route-copy { position:relative; min-height:7.1rem; }
.atlas-route-copy:before { content:''; position:absolute; top:-.85rem; left:-.9rem; width:4.5rem; height:2px; background:linear-gradient(90deg,var(--route-accent,#49D8E8),transparent); }
.atlas-route-meta { display:flex; justify-content:space-between; gap:.5rem; color:var(--muted); font-size:.55rem; font-weight:850; letter-spacing:.13em; }
.atlas-route-meta span:last-child { color:var(--signal); }
.atlas-route-copy h3 { margin:.65rem 0 .3rem; color:var(--heading); font-size:1rem; font-weight:780; letter-spacing:-.025em; }
.atlas-route-copy p { margin:0; color:var(--muted); font-size:.75rem; line-height:1.45; }
.stApp .st-key-atlas-chapter-explorer [data-testid="stButton"] > button[kind="primary"],.stApp .st-key-atlas-chapter-explorer [data-testid="stBaseButton-primary"] { min-height:2.2rem; padding:.4rem .55rem; border:1px solid #2D5067 !important; border-radius:7px; color:#EAF6FB !important; -webkit-text-fill-color:#EAF6FB !important; background:#102337 !important; font-size:.6rem; font-weight:820; letter-spacing:.09em; transition:transform .18s ease,background .18s ease,border-color .18s ease; }
.stApp .st-key-atlas-chapter-explorer [data-testid="stButton"] > button[kind="primary"] *, .stApp .st-key-atlas-chapter-explorer [data-testid="stBaseButton-primary"] * { color:#EAF6FB !important; -webkit-text-fill-color:#EAF6FB !important; }
.stApp .st-key-atlas-chapter-explorer [data-testid="stButton"] > button[kind="primary"]:hover,.stApp .st-key-atlas-chapter-explorer [data-testid="stBaseButton-primary"]:hover { transform:translateY(-1px); border-color:#49D8E8 !important; background:#18344B !important; }
.stApp .st-key-atlas-chapter-explorer [data-testid="stButton"] > button[kind="primary"]:focus-visible,.stApp .st-key-atlas-chapter-explorer [data-testid="stBaseButton-primary"]:focus-visible { outline:3px solid var(--signal-bright) !important; outline-offset:2px; }
@media(max-width:760px) {
  .atlas-explorer-heading {align-items:flex-start; flex-direction:column;}
  .st-key-atlas-chapter-explorer [data-testid="stHorizontalBlock"] {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.5rem;}
  .st-key-atlas-chapter-explorer [data-testid="column"] {width:auto !important; flex:none !important;}
  [class*="st-key-atlas-route-card-"] {min-height:10rem; padding:.7rem;}
}
@media(max-width:420px) {
  .st-key-atlas-chapter-explorer [data-testid="stHorizontalBlock"] {grid-template-columns:1fr;}
  [class*="st-key-atlas-route-card-"] {min-height:auto;}
  .atlas-route-copy {min-height:6.2rem;}
}
@media(prefers-reduced-motion:reduce) { [class*="st-key-atlas-route-card-"] {transition:none;} [class*="st-key-atlas-route-card-"]:has(button:hover) {transform:none;} .st-key-atlas-chapter-explorer [data-testid="stButton"] > button {transition:none !important;} }
@media(prefers-reduced-motion:reduce) { .st-key-atlas-navigation-map:after {animation:none !important;display:none;} .st-key-atlas-home-console [data-testid="stButton"] > button {transition:none !important;} }
</style>
"""

def inject_css() -> None:
    theme = st.session_state.get("ui_theme", "Light")
    st.markdown(f'<div data-theme="{"dark" if theme == "Dark" else "light"}"></div>', unsafe_allow_html=True)
    st.markdown(CSS, unsafe_allow_html=True)

def plotly_config() -> dict:
    return {"displaylogo": False, "responsive": True}
