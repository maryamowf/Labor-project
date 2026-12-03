"""
Labor Market Intelligence - Streamlit Dashboard (Calm Orbit + glow theme, star-schema data)
Run:  pip install -r requirements.txt && streamlit run app.py

What is new
  * Calm, low-glare dark palette + Inter / Cairo fonts (Cairo renders the Arabic city names).
  * Motion: orbiting rings in the hero, animated donuts (sweep-in, hover focus), count-up KPIs,
    staggered fade-ins. Everything respects "reduce motion" in the OS.
  * Built on the 10 star-schema tables (4 dim_*, 5 fact_*, data_quality_log).
  * Data can be replaced from the sidebar ("Update data") or by overwriting the CSVs in ./data.

Analytical rules preserved
  * Real and Synthetic cohorts are never combined.
  * NULL != 0: uncomputable gaps stay N/A or are separated cleanly.
  * Repeated totals (total_role_jobs, cohort_total_talent) are never summed over detail rows.
  * Every result surfaces its sample size (n) and data scope.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

DATA = Path(__file__).parent / "data"

st.set_page_config(
    page_title="Labor Market Intelligence",
    page_icon="◐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------------- theme
# Soft slate background, desaturated accents, off-white text: low glare, still readable.
BG = "#10161C"
CARD = "#171F28"
ELEV = "#1D2733"
BORDER = "#2B3846"
TEXT = "#DDE5EC"
MUTED = "#92A1B2"

TEAL = "#5DB5A4"
BLUE = "#6C9FD4"
SAND = "#D8B67C"
LAV = "#A596D3"
CORAL = "#D98A82"
SAGE = "#8DBB93"
SKY = "#7FC1DA"
COLORWAY = [TEAL, BLUE, SAND, LAV, CORAL, SAGE, SKY]

FONT_STACK = "'Inter','Cairo','Segoe UI',system-ui,-apple-system,sans-serif"
FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
    "&family=Cairo:wght@400;600&display=swap');"
)

THEME = {
    "__BG__": BG, "__CARD__": CARD, "__ELEV__": ELEV, "__BORDER__": BORDER,
    "__TEXT__": TEXT, "__MUTED__": MUTED, "__TEAL__": TEAL, "__BLUE__": BLUE,
    "__SAND__": SAND, "__LAV__": LAV, "__CORAL__": CORAL, "__FONT__": FONT_STACK,
    "__IMPORT__": FONT_IMPORT,
}


def themed(text: str) -> str:
    for token, value in THEME.items():
        text = text.replace(token, value)
    return text


APP_CSS = """
<style>
__IMPORT__
@keyframes fadeUp { 0% {opacity:0; transform:translateY(10px);} 100% {opacity:1; transform:translateY(0);} }
@keyframes spin   { to { transform: rotate(360deg); } }
@keyframes spinr  { to { transform: rotate(-360deg); } }
@keyframes breathe{ 0%,100% {transform:scale(.94); opacity:.78;} 50% {transform:scale(1.06); opacity:1;} }
@keyframes sheen  { 0% {transform:translateX(-120%);} 100% {transform:translateX(260%);} }

.stApp { background: radial-gradient(1100px 520px at 90% -10%, rgba(93,181,164,.08), transparent 60%),
                     radial-gradient(900px 480px at -5% 10%, rgba(108,159,212,.07), transparent 60%), __BG__;
         color: __TEXT__; }
.stApp, .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp li,
.stApp input, .stApp textarea, .stApp button, .stApp [data-baseweb="tab"],
.stApp [data-baseweb="select"] div, .stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stMarkdownContainer"] { font-family: __FONT__ !important; }
.stApp h2, .stApp h3 { color: __TEXT__; letter-spacing: -0.01em; font-weight: 600; }
.block-container { max-width: 1480px; padding-top: 1.3rem; padding-bottom: 2.4rem; }
footer { visibility: hidden; }
[data-testid="stSidebar"] { background: #0D1218; border-right: 1px solid __BORDER__; }

/* ---------- hero with orbiting rings ---------- */
.hero { position:relative; overflow:hidden; border-radius:20px; padding:1.9rem 2.2rem; margin-bottom:1.1rem;
        background: linear-gradient(120deg, #16212C 0%, #1A2B36 55%, #1B3238 100%);
        border:1px solid __BORDER__; animation: fadeUp .6s ease-out both; }
.hero::after { content:""; position:absolute; top:0; left:0; width:35%; height:2px;
        background: linear-gradient(90deg, transparent, __TEAL__, __BLUE__, transparent);
        animation: sheen 6s ease-in-out infinite; }
.hero-text { position:relative; z-index:2; max-width:68%; }
.hero h1 { margin:0 0 .4rem 0; font-size:1.9rem; font-weight:700; letter-spacing:-0.015em; color:#EEF3F7; }
.hero p  { margin:0; color:#A9BBC9; font-size:.98rem; line-height:1.55; }
.chip-row { display:flex; flex-wrap:wrap; gap:8px; margin-top:1rem; }
.chip { display:inline-flex; align-items:center; gap:7px; padding:4px 12px; border-radius:999px;
        font-size:.76rem; font-weight:500; color:#D5E0E8; background:rgba(93,181,164,.10);
        border:1px solid rgba(93,181,164,.28); transition:transform .2s ease, border-color .2s ease; }
.chip:hover { transform:translateY(-2px); border-color:__TEAL__; }
.dot { width:7px; height:7px; border-radius:50%; background:__TEAL__; box-shadow:0 0 8px __TEAL__;
       animation: breathe 2.6s ease-in-out infinite; display:inline-block; }
.hero-orbit { position:absolute; right:3.4rem; top:50%; width:136px; height:136px; margin-top:-68px; pointer-events:none; z-index:1; }
.hero-orbit .ring { position:absolute; inset:0; border-radius:50%; border:1px dashed rgba(93,181,164,.38); }
.hero-orbit .ring::after { content:""; position:absolute; top:-4px; left:50%; width:8px; height:8px; margin-left:-4px;
        border-radius:50%; background:var(--c); box-shadow:0 0 10px var(--c); }
.hero-orbit .r1 { --c:__TEAL__; animation: spin 26s linear infinite; }
.hero-orbit .r2 { --c:__BLUE__; inset:18px; border-color:rgba(108,159,212,.38); animation: spinr 18s linear infinite; }
.hero-orbit .r3 { --c:__SAND__; inset:37px; border-style:solid; border-color:rgba(216,182,124,.26); animation: spin 12s linear infinite; }
.hero-orbit .core { position:absolute; inset:54px; border-radius:50%;
        background: radial-gradient(circle at 35% 30%, #9ADBCB, #3F8F80); animation: breathe 4.2s ease-in-out infinite; }
@media (max-width: 950px) { .hero-orbit { display:none; } .hero-text { max-width:100%; } }

/* ---------- notes / insights ---------- */
.note, .warn { border-radius:10px; padding:.8rem 1.05rem; margin:.35rem 0 1rem 0; font-size:.9rem;
        animation: fadeUp .45s ease-out both; }
.note { background:__CARD__; border:1px solid __BORDER__; border-left:4px solid __BLUE__; color:__TEXT__; }
.warn { background:rgba(216,182,124,.08); border:1px solid rgba(216,182,124,.30); border-left:4px solid __SAND__; color:#EBD9B4; }
.insight { background:__CARD__; border:1px solid __BORDER__; border-left:3px solid __TEAL__; border-radius:12px;
        padding:.85rem 1.05rem; margin-bottom:.65rem; color:__TEXT__; font-size:.92rem;
        transition:transform .2s ease, border-color .2s ease; }
.insight:hover { transform:translateX(3px); border-color:__BLUE__; }
.insight-tag { display:inline-block; font-size:.68rem; font-weight:700; text-transform:uppercase; letter-spacing:.06em;
        color:#BFE3DA; background:rgba(93,181,164,.16); border:1px solid rgba(93,181,164,.25);
        padding:2px 8px; border-radius:6px; margin-right:8px; }

.scope { display:flex; gap:9px; align-items:flex-start; font-size:.8rem; color:__MUTED__; line-height:1.5;
        border:1px dashed __BORDER__; border-radius:10px; padding:.5rem .85rem; margin:.1rem 0 .9rem 0; }
.scope code { color:#BFD6E6; background:rgba(108,159,212,.12); padding:0 5px; border-radius:4px; }
.scope-dot { flex:none; width:7px; height:7px; margin-top:.45rem; border-radius:50%; background:__BLUE__; }

/* ---------- tabs, charts ---------- */
.stTabs [data-baseweb="tab-list"] { gap:6px; background:__CARD__; padding:6px; border-radius:12px; border:1px solid __BORDER__; }
.stTabs [data-baseweb="tab"] { border-radius:8px; color:__MUTED__; font-weight:500; padding:8px 14px; transition:all .2s ease; }
.stTabs [aria-selected="true"] { background:rgba(93,181,164,.16) !important; color:#EAF4F1 !important;
        border:1px solid rgba(93,181,164,.40) !important; }
[data-testid="stPlotlyChart"] { animation: fadeUp .6s ease-out both; }
[data-testid="stDataFrame"] { animation: fadeUp .6s ease-out both; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
"""
st.markdown(themed(APP_CSS), unsafe_allow_html=True)


# <<COMPONENTS>>
# ----------------------------------------------------------------------------- animated components
import json  # noqa: E402

_COMPONENT_BASE = """
<style>
__IMPORT__
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:transparent;font-family:__FONT__;color:__TEXT__}
@keyframes fadeUp{0%{opacity:0;transform:translateY(10px)}100%{opacity:1;transform:translateY(0)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes spinr{to{transform:rotate(-360deg)}}
@media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important}}
</style>
"""

_DONUT = """
<style>
.card{background:__CARD__;border:1px solid __BORDER__;border-radius:16px;padding:16px 18px;height:__H__px;
      animation:fadeUp .6s ease-out both;overflow:hidden}
.ttl{font-size:15px;font-weight:600;margin:0 0 6px 0;color:__TEXT__}
.row{display:flex;gap:18px;align-items:center;flex-wrap:wrap;height:calc(100% - 28px)}
.dwrap{width:__D__px;height:__D__px;flex:none}
svg{width:100%;height:100%;overflow:visible;display:block}
.ring2{transform-origin:110px 110px;animation:spin 48s linear infinite}
.orbit{transform-origin:110px 110px;animation:spin 14s linear infinite}
.sweep{transform-origin:110px 110px;animation:sweepIn 1.5s cubic-bezier(.2,.8,.2,1) both}
@keyframes sweepIn{from{transform:rotate(-140deg);opacity:0}to{transform:rotate(0);opacity:1}}
.seg{cursor:pointer}
.legend{flex:1;min-width:150px;display:flex;flex-direction:column;gap:6px;max-height:100%;overflow:auto}
.lg{padding:6px 9px;border-radius:9px;border:1px solid transparent;cursor:default;
    transition:background .2s ease,border-color .2s ease,opacity .2s ease;animation:fadeUp .5s ease-out both}
.lg.on{background:__ELEV__;border-color:__BORDER__}
.lg.dim{opacity:.45}
.top{display:flex;align-items:center;gap:8px;font-size:12.5px}
.sw{width:9px;height:9px;border-radius:50%;flex:none}
.nm{flex:1;color:__TEXT__;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vl{color:__MUTED__;font-variant-numeric:tabular-nums}
.bar{height:4px;border-radius:4px;background:#232F3B;margin-top:5px;overflow:hidden}
.bar i{display:block;height:100%;width:0;border-radius:4px;transition:width 1.1s cubic-bezier(.22,.8,.2,1)}
text{font-family:__FONT__}
</style>
<div class="card"><div class="ttl">__TITLE__</div>
<div class="row"><div class="dwrap">
<svg viewBox="0 0 220 220" id="svg">
  <g class="ring2"><circle cx="110" cy="110" r="102" fill="none" stroke="#33414F" stroke-width="1" stroke-dasharray="2 7"/></g>
  <g class="orbit"><circle cx="110" cy="8" r="3.4" fill="__TEAL__"/><circle cx="110" cy="8" r="7" fill="__TEAL__" opacity=".18"/></g>
  <circle cx="110" cy="110" r="78" fill="none" stroke="#1F2A35" stroke-width="24"/>
  <g class="sweep" id="segs"></g>
  <text id="big" x="110" y="112" text-anchor="middle" font-size="27" font-weight="700" fill="__TEXT__">0</text>
  <text id="lab" x="110" y="132" text-anchor="middle" font-size="11" fill="__MUTED__">__CENTER__</text>
</svg></div><div class="legend" id="legend"></div></div></div>
<script>(function(){
const DATA=__DATA__, CENTER="__CENTER__", NS="http://www.w3.org/2000/svg";
const R=78, C=2*Math.PI*R, total=DATA.reduce((a,d)=>a+d.value,0)||1;
const fmt=v=>Math.round(v).toLocaleString('en-US');
const reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const segsG=document.getElementById('segs'), legend=document.getElementById('legend');
const big=document.getElementById('big'), lab=document.getElementById('lab');
const segs=[], rows=[]; let cum=0;
function countTo(el,to,dur){ if(reduce){el.textContent=fmt(to);return}
  const t0=performance.now(); (function f(t){const k=Math.min((t-t0)/dur,1),e=1-Math.pow(1-k,3);
  el.textContent=fmt(to*e); if(k<1)requestAnimationFrame(f)})(t0)}
DATA.forEach((d,i)=>{
  const f=d.value/total, gap=DATA.length>1?3:0, len=Math.max(f*C-gap,0.6);
  const c=document.createElementNS(NS,'circle');
  c.setAttribute('cx',110);c.setAttribute('cy',110);c.setAttribute('r',R);c.setAttribute('fill','none');
  c.setAttribute('stroke',d.color);c.setAttribute('stroke-width',24);
  c.setAttribute('transform','rotate(-90 110 110)');c.setAttribute('class','seg');
  c.style.strokeDashoffset=-(cum*C+gap/2);
  c.style.strokeDasharray=reduce?(len+' '+(C-len)):('0 '+C);
  c.style.transition='stroke-dasharray 1.1s cubic-bezier(.22,.8,.2,1) '+(0.2+i*0.16)+'s, stroke-width .25s ease, opacity .25s ease';
  segsG.appendChild(c); segs.push({c,len}); cum+=f;
  const r=document.createElement('div'); r.className='lg'; r.style.animationDelay=(0.25+i*0.08)+'s';
  r.innerHTML='<div class="top"><span class="sw" style="background:'+d.color+'"></span><span class="nm" title="'+
    d.label.replace(/"/g,'&quot;')+'">'+d.label+'</span><span class="vl">'+fmt(d.value)+' · '+(f*100).toFixed(1)+'%</span></div>'+
    '<div class="bar"><i style="background:'+d.color+'"></i></div>';
  legend.appendChild(r); rows.push(r);
  setTimeout(()=>{r.querySelector('i').style.width=(f*100)+'%'},reduce?0:350+i*90);
  c.addEventListener('mouseenter',()=>focus(i)); r.addEventListener('mouseenter',()=>focus(i));
  c.addEventListener('mouseleave',reset); r.addEventListener('mouseleave',reset);
});
requestAnimationFrame(()=>setTimeout(()=>segs.forEach(s=>{s.c.style.strokeDasharray=s.len+' '+(C-s.len)}),40));
countTo(big,total,1400);
function focus(i){
  segs.forEach((s,j)=>{s.c.style.opacity=j===i?1:.3; s.c.setAttribute('stroke-width',j===i?30:24)});
  rows.forEach((r,j)=>{r.classList.toggle('on',j===i); r.classList.toggle('dim',j!==i)});
  big.textContent=(DATA[i].value/total*100).toFixed(1)+'%';
  lab.textContent=DATA[i].label.length>20?DATA[i].label.slice(0,19)+'…':DATA[i].label;
}
function reset(){
  segs.forEach(s=>{s.c.style.opacity=1; s.c.setAttribute('stroke-width',24)});
  rows.forEach(r=>{r.classList.remove('on','dim')});
  big.textContent=fmt(total); lab.textContent=CENTER;
}
})();
</script>
"""

_KPI = """
<style>
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;padding:2px 2px 30px}
.k{position:relative;background:__CARD__;border:1px solid __BORDER__;border-radius:14px;padding:14px 16px 13px;
   overflow:hidden;animation:fadeUp .55s ease-out both;transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease}
.k::before{content:"";position:absolute;left:0;top:0;right:0;height:3px;background:linear-gradient(90deg,__TEAL__,__BLUE__)}
.k:hover{transform:translateY(-3px);border-color:#3C5266;box-shadow:0 14px 30px -10px rgba(93,181,164,.55)}
.k{box-shadow:0 14px 26px -14px rgba(93,181,164,.42)}
.k::after{content:"";position:absolute;left:0;right:0;bottom:0;height:40px;pointer-events:none;
   background:radial-gradient(ellipse at 50% 100%,rgba(93,181,164,.6),rgba(108,159,212,.22) 55%,transparent 78%);border-bottom:2px solid rgba(93,181,164,.75);border-radius:0 0 14px 14px;
   animation:glow 3.8s ease-in-out infinite}
@keyframes glow{0%,100%{opacity:.55}50%{opacity:1}}
.lbl{font-size:12.5px;color:__MUTED__;font-weight:500;margin-bottom:6px}
.val{font-size:27px;font-weight:700;letter-spacing:-.01em;color:#EEF3F7;font-variant-numeric:tabular-nums}
.sub{font-size:11.5px;color:__MUTED__;margin-top:3px;min-height:14px}
.mini{position:absolute;right:14px;top:16px;width:42px;height:42px}
.mini circle{fill:none;stroke-width:5}
.mini .tr{stroke:#25313D}
.mini .pg{stroke:__TEAL__;stroke-linecap:round;transform:rotate(-90deg);transform-origin:50% 50%;
          transition:stroke-dashoffset 1.3s cubic-bezier(.22,.8,.2,1) .3s}
</style>
<div class="grid" id="g"></div>
<script>(function(){
const ITEMS=__ITEMS__;
const reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const g=document.getElementById('g'), CIRC=2*Math.PI*17;
const fmtN=(v,d)=>v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
ITEMS.forEach((it,i)=>{
  const k=document.createElement('div'); k.className='k'; k.style.animationDelay=(i*0.09)+'s';
  const ring=(it.ring!==null&&it.ring!==undefined)
    ? '<svg class="mini" viewBox="0 0 42 42"><circle class="tr" cx="21" cy="21" r="17"/><circle class="pg" cx="21" cy="21" r="17" stroke-dasharray="'+CIRC+'" stroke-dashoffset="'+CIRC+'"/></svg>':'';
  k.innerHTML=ring+'<div class="lbl">'+it.label+'</div><div class="val">–</div><div class="sub">'+(it.sub||'')+'</div>';
  g.appendChild(k);
  const v=k.querySelector('.val'), pre=it.prefix||'', suf=it.suffix||'';
  if(typeof it.value==='string'||it.value===null){ v.textContent=it.value===null?'N/A':it.value; }
  else if(reduce){ v.textContent=pre+fmtN(it.value,it.decimals||0)+suf; }
  else { const t0=performance.now()+i*90, D=1300;
    (function f(t){ if(t<t0){requestAnimationFrame(f);return}
      const p=Math.min((t-t0)/D,1), e=1-Math.pow(1-p,3);
      v.textContent=pre+fmtN(it.value*e,it.decimals||0)+suf; if(p<1)requestAnimationFrame(f)})(performance.now()); }
  if(ring){ const pg=k.querySelector('.pg'); setTimeout(()=>{pg.style.strokeDashoffset=CIRC*(1-Math.max(0,Math.min(1,it.ring)))},60); }
});
})();
</script>
"""


def _safe_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def donut_html(title: str, items, center_label: str = "Total", height: int = 330) -> str:
    """items: list of (label, value, color). Zero / NaN values are dropped."""
    data = [
        {"label": str(label), "value": float(value), "color": color}
        for label, value, color in items
        if value is not None and not pd.isna(value) and float(value) > 0
    ]
    diameter = min(240, height - 70)
    html = (
        _COMPONENT_BASE + _DONUT
    ).replace("__DATA__", _safe_json(data)).replace("__TITLE__", str(title)) \
     .replace("__CENTER__", str(center_label)).replace("__H__", str(height - 6)) \
     .replace("__D__", str(diameter))
    return themed(html)


def kpi_html(items) -> str:
    """items: dicts with label, value (number | str | None), optional decimals/prefix/suffix/sub/ring(0-1)."""
    clean = []
    for it in items:
        it = dict(it)
        v = it.get("value")
        if isinstance(v, (float, np.floating)) and np.isnan(v):
            it["value"] = None
        elif isinstance(v, (np.integer, np.floating)):
            it["value"] = float(v)
        clean.append(it)
    return themed((_COMPONENT_BASE + _KPI).replace("__ITEMS__", _safe_json(clean)))
# <<END_COMPONENTS>>


def donut(title, items, center_label="Total", height=330):
    components.html(donut_html(title, items, center_label, height), height=height, scrolling=False)


def kpis(items, height=140):
    components.html(kpi_html(items), height=height, scrolling=False)


def note(text, kind="note"):
    st.markdown(f'<div class="{kind}">{text}</div>', unsafe_allow_html=True)


def show(fig, height=430):
    fig.update_layout(
        height=height,
        template="plotly_dark",
        colorway=COLORWAY,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT, family=FONT_STACK, size=13),
        margin=dict(l=12, r=26, t=56, b=14),
        title_font=dict(size=16, color=TEXT),
        legend_title_text="",
        transition=dict(duration=600, easing="cubic-in-out"),
        hoverlabel=dict(bgcolor=ELEV, bordercolor=BORDER, font=dict(color=TEXT, family=FONT_STACK)),
    )
    fig.update_xaxes(gridcolor="#222D39", zerolinecolor="#33414F", linecolor="#2B3846")
    fig.update_yaxes(gridcolor="#222D39", zerolinecolor="#33414F", linecolor="#2B3846")
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:
        st.plotly_chart(fig, use_container_width=True)


def show_df(df, **kw):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kw)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kw)


# ----------------------------------------------------------------------------- data (star schema: 10 tables)
GAP_COLS = ["role_key", "skill_key", "cohort_type", "total_candidates", "total_jobs", "market_demand_pct",
            "talent_supply_pct", "skill_gap_pct", "avg_readiness", "has_job_data", "measured", "gap_status_label"]

# name -> (required columns, grain)
SCHEMA = {
    "dim_role": (["role_key", "role_name"], "one row per role"),
    "dim_skill": (["skill_key", "skill_name"], "one row per skill"),
    "dim_cohort": (["cohort_key", "cohort_type", "is_synthetic", "governorate", "skill_level"],
                   "one row per cohort type x governorate x skill level"),
    "dim_market_source": (["market_source_key", "source", "country", "location", "market"],
                          "one row per source x country x location"),
    "fact_market_demand": (["role_key", "market_source_key", "jobs_count"], "role x market source"),
    "fact_role_skills": (["role_key", "skill_key", "jobs_with_skill", "total_role_jobs", "market_demand_pct"],
                         "role x skill (total_role_jobs repeats on every row of a role)"),
    "fact_talent_cohort": (["role_key", "cohort_key", "cohort_type", "talent_count", "avg_readiness",
                            "sample_learning_methods", "sample_biggest_challenges", "cohort_total_talent"],
                           "role x cohort group (cohort_total_talent repeats on every row)"),
    "fact_skill_gap_real": (GAP_COLS, "role x skill, REAL cohort only"),
    "fact_skill_gap_synthetic": (GAP_COLS, "role x skill, SYNTHETIC cohort only"),
    "data_quality_log": (["dataset_name", "row_count", "notes"], "one row per logged dataset"),
}
FACTS = [n for n in SCHEMA if n.startswith("fact_")]
LOG_NAME = {  # loaded table -> name used inside data_quality_log
    "fact_market_demand": "gold_market_demand", "fact_role_skills": "gold_role_skills",
    "fact_talent_cohort": "gold_talent_by_cohort", "fact_skill_gap_real": "gold_skill_gap_real",
    "fact_skill_gap_synthetic": "gold_skill_gap_synthetic",
}


@st.cache_data
def load_default(name: str) -> pd.DataFrame:
    path = DATA / f"{name}.csv"
    if not path.exists():
        st.error(f"Missing file `data/{name}.csv`. Put the 10 star-schema CSVs inside the `data` folder.")
        st.stop()
    return pd.read_csv(path)


def match_dataset(filename: str):
    stem = Path(filename).stem.lower()
    for key in sorted(SCHEMA, key=len, reverse=True):
        if key in stem:
            return key
    return None


def read_upload(file) -> pd.DataFrame:
    for enc in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            file.seek(0)
            df = pd.read_csv(file, encoding=enc)
            df.columns = [str(c).strip() for c in df.columns]
            return df
        except UnicodeDecodeError:
            continue
    raise ValueError("could not decode the file")


if "up_gen" not in st.session_state:
    st.session_state.up_gen = 0

overrides, upload_msgs = {}, []
with st.sidebar.expander("Update data", expanded=False):
    st.caption("Drop new CSV files for any of the 10 tables (dim_*, fact_*, data_quality_log). Files are matched by "
               "name (e.g. `fact_role_skills (2).csv`) and checked for required columns. Everything recomputes instantly.")
    uploaded = st.file_uploader(
        "Updated CSV files", type=["csv"], accept_multiple_files=True,
        key=f"uploads_{st.session_state.up_gen}",
    )
    for f_ in uploaded or []:
        key = match_dataset(f_.name)
        if key is None:
            upload_msgs.append(("warn", f"`{f_.name}`: name does not match any of the 10 tables - ignored."))
            continue
        try:
            df_up = read_upload(f_)
        except Exception as exc:  # noqa: BLE001
            upload_msgs.append(("warn", f"`{f_.name}`: could not be read ({exc})."))
            continue
        missing = [c for c in SCHEMA[key][0] if c not in df_up.columns]
        if missing:
            upload_msgs.append(("warn", f"`{f_.name}` is missing columns: {', '.join(missing)} - ignored."))
            continue
        overrides[key] = df_up
        upload_msgs.append(("ok", f"`{key}` replaced ({len(df_up):,} rows)."))
    for kind, msg in upload_msgs:
        (st.success if kind == "ok" else st.warning)(msg)
    if uploaded:
        if st.button("Reset to default files"):
            st.session_state.up_gen += 1
            st.rerun()


def get(name: str) -> pd.DataFrame:
    return overrides[name].copy() if name in overrides else load_default(name).copy()


raw = {n: get(n) for n in SCHEMA}
ROLE_LABEL = {"Engineering": "Engineering (mixed: AI + civil/mech.)"}
join_checks = []


def lookup(fact: pd.DataFrame, dim: pd.DataFrame, key: str, cols, fact_name: str, dim_name: str) -> pd.DataFrame:
    """Many-to-one lookup of dimension attributes. Row count must not change (grain is preserved)."""
    try:
        out = fact.merge(dim[[key] + list(cols)], on=key, how="left", validate="many_to_one")
    except Exception as exc:  # noqa: BLE001
        st.error(f"Join {fact_name} -> {dim_name} on `{key}` is not many-to-one: {exc}")
        st.stop()
    unmatched = int(out[cols[0]].isna().sum())
    ok = len(out) == len(fact) and unmatched == 0
    join_checks.append({
        "Join": f"{fact_name} -> {dim_name} ({key})", "Rows before": len(fact), "Rows after": len(out),
        "Unmatched keys": unmatched, "Result": "OK" if ok else "Check",
    })
    return out


def with_role(df, fact_name):
    out = lookup(df, raw["dim_role"], "role_key", ["role_name"], fact_name, "dim_role")
    out["role"] = out["role_name"].replace(ROLE_LABEL)
    return out


def with_skill(df, fact_name):
    out = lookup(df, raw["dim_skill"], "skill_key", ["skill_name"], fact_name, "dim_skill")
    return out.rename(columns={"skill_name": "skill"})


market = with_role(raw["fact_market_demand"], "fact_market_demand")
market = lookup(market, raw["dim_market_source"], "market_source_key",
                ["source", "country", "location", "market"], "fact_market_demand", "dim_market_source")
join_checks.append({
    "Join": "SUM(jobs_count) preserved after joins", "Rows before": int(raw["fact_market_demand"]["jobs_count"].sum()),
    "Rows after": int(market["jobs_count"].sum()), "Unmatched keys": 0,
    "Result": "OK" if raw["fact_market_demand"]["jobs_count"].sum() == market["jobs_count"].sum() else "Check",
})

rskills = with_skill(with_role(raw["fact_role_skills"], "fact_role_skills"), "fact_role_skills")

talent = with_role(raw["fact_talent_cohort"], "fact_talent_cohort")
talent = lookup(talent, raw["dim_cohort"], "cohort_key", ["governorate", "skill_level"], "fact_talent_cohort", "dim_cohort")

gap_real = with_skill(with_role(raw["fact_skill_gap_real"], "fact_skill_gap_real"), "fact_skill_gap_real")
gap_syn = with_skill(with_role(raw["fact_skill_gap_synthetic"], "fact_skill_gap_synthetic"), "fact_skill_gap_synthetic")
dq = raw["data_quality_log"]

S_UNMEAS = "Supply unknown - skill not in the survey form"
S_NODATA = "Demand unknown - skill not listed in job data"
S_POS = "Demand higher than supply"
S_NEG = "Supply equal to or higher than demand"
STATUS_COLOR = {S_POS: CORAL, S_NEG: SAGE, S_NODATA: SAND, S_UNMEAS: "#7B8A9A"}

for g in (gap_real, gap_syn):
    for c in ("has_job_data", "measured"):
        g[c] = g[c].astype(str).str.lower().eq("true")
    gp = pd.to_numeric(g["skill_gap_pct"], errors="coerce")
    g["skill_gap_pct"] = gp
    g["status"] = np.select(
        [~g["measured"], g["measured"] & ~g["has_job_data"], g["measured"] & g["has_job_data"] & (gp > 0),
         g["measured"] & g["has_job_data"] & (gp <= 0)],
        [S_UNMEAS, S_NODATA, S_POS, S_NEG], default=S_NODATA,
    )

# NULL text -> "Not specified" (never an empty cell). Numeric NULLs stay NULL.
for c in talent.columns:
    if not pd.api.types.is_numeric_dtype(talent[c]):
        talent[c] = talent[c].fillna("Not specified").replace("", "Not specified")


def wmean(values, weights):
    v = pd.to_numeric(values, errors="coerce")
    w = pd.to_numeric(weights, errors="coerce")
    ok = v.notna() & w.notna() & (w > 0)
    return float(np.average(v[ok], weights=w[ok])) if ok.any() else np.nan


def cohort_n(ctype_: str) -> int:
    """cohort_total_talent repeats on every detail row, so take ONE value, never a sum."""
    sub = talent[talent["cohort_type"] == ctype_]["cohort_total_talent"]
    return int(sub.iloc[0]) if len(sub) else 0


def scope(text):
    st.markdown(f'<div class="scope"><span class="scope-dot"></span><span>{text}</span></div>', unsafe_allow_html=True)


def source_tag(text):
    st.caption(text)


# per-role totals: ONE value per role (never summed over detail rows)
role_jobs = rskills.groupby("role")["total_role_jobs"].first()
market_roles = sorted(market["role"].unique())
n_roles_market = len(market_roles)
covered_roles = sorted(r for r in role_jobs.index if r in set(market_roles))
n_covered = len(covered_roles)
covered_jobs = int(role_jobs.loc[covered_roles].sum()) if covered_roles else 0
total_jobs_all = int(market["jobs_count"].sum())

# ----------------------------------------------------------------------------- sidebar
st.sidebar.markdown("### Controls")
cohort = st.sidebar.radio(
    "Student cohort",
    ["Real survey", "Synthetic (test data)"],
    help="Real and synthetic respondents are never combined. This switch drives the Skill Gap and Talent tabs.",
)
is_real = cohort.startswith("Real")
ctype = "real" if is_real else "synthetic"
gap = gap_real if is_real else gap_syn
gap_table = "fact_skill_gap_real" if is_real else "fact_skill_gap_synthetic"
tal = talent[talent["cohort_type"] == ctype]

min_n = st.sidebar.slider(
    "Minimum students per role", 1, 20, 5,
    help="Roles with fewer students than this are hidden from gap and readiness charts "
         "because a few respondents cannot represent a role.",
)
st.sidebar.markdown("---")
st.sidebar.caption(
    "Job data: ArabJobs + AI Jobs 2025-2026. Student data: Google Forms survey. "
    "Salary is excluded (estimated values only)."
)

# ----------------------------------------------------------------------------- hero
n_real, n_syn = cohort_n("real"), cohort_n("synthetic")
data_chip = (f"{len(overrides)} file(s) updated live" if overrides else "Default star-schema files")

st.markdown(
    f"""<div class="hero">
<div class="hero-orbit"><span class="ring r1"></span><span class="ring r2"></span><span class="ring r3"></span><span class="core"></span></div>
<div class="hero-text">
<h1>Labor Market Intelligence Platform</h1>
<p>What the job market asks for, and what students in Egypt actually have.</p>
<div class="chip-row">
<span class="chip"><span class="dot"></span>{total_jobs_all:,} job postings</span>
<span class="chip">{n_roles_market} roles · {market['market'].nunique()} markets</span>
<span class="chip">Active cohort: {'REAL' if is_real else 'SYNTHETIC'} (n = {(n_real if is_real else n_syn):,})</span>
<span class="chip">Data: {data_chip}</span>
</div></div></div>""",
    unsafe_allow_html=True,
)

if not is_real:
    note(
        "<b>Synthetic data selected.</b> These rows were generated to test the pipeline. "
        "They are <b>not</b> real respondents - do not read them as real-world findings.",
        "warn",
    )

tabs = st.tabs(["Overview", "In-Demand Skills", "Skill Gap", "Talent", "Data Quality"])

# ============================================================================= OVERVIEW
with tabs[0]:
    scope(
        f"<b>Data scope:</b> <code>fact_market_demand</code> with <code>dim_role</code> and <code>dim_market_source</code> "
        f"(grain: role × market source). {n_roles_market} roles, {market['market'].nunique()} markets, "
        f"{market['source'].nunique()} sources. Job counts only - salary is excluded. "
        "AI Jobs postings are global, so they carry no country."
    )
    fc1, fc2, fc3 = st.columns(3)
    all_markets = sorted(market["market"].unique())
    all_sources = sorted(market["source"].unique())
    sel_m = fc1.multiselect("Market", all_markets, default=all_markets, key="f_market")
    sel_r = fc2.multiselect("Role", market_roles, default=market_roles, key="f_role")
    sel_s = fc3.multiselect("Source", all_sources, default=all_sources, key="f_source")
    f = market[market["market"].isin(sel_m) & market["role"].isin(sel_r) & market["source"].isin(sel_s)]
    if f.empty:
        st.warning("Nothing matches the selected filters. Select at least one market, role and source.")
    else:
        jobs_sel = int(f["jobs_count"].sum())  # SUM(jobs_count)
        egypt = f.loc[f["market"] == "Egypt", "jobs_count"].sum()
        share = egypt / jobs_sel if jobs_sel else 0
        kpis([
            {"label": "Job postings", "value": float(jobs_sel), "sub": "SUM(jobs_count), current filters"},
            {"label": "Roles", "value": float(f["role"].nunique()), "sub": f"of {n_roles_market} role families"},
            {"label": "Countries", "value": float(f.loc[f["country"] != "Global", "country"].nunique()),
             "sub": "excluding the global AI set"},
            {"label": "Egypt share", "value": round(share * 100, 1), "decimals": 1, "suffix": "%",
             "ring": share, "sub": "of the filtered postings"},
        ])

        c1, c2 = st.columns([1, 1.5])
        by_mkt = f.groupby("market", as_index=False)["jobs_count"].sum().sort_values("jobs_count", ascending=False)
        with c1:
            donut(
                "Jobs by market",
                [(m, v, COLORWAY[i % len(COLORWAY)]) for i, (m, v) in enumerate(zip(by_mkt["market"], by_mkt["jobs_count"]))],
                center_label="job postings", height=420,
            )
            source_tag("Dataset: fact_market_demand · jobs_count summed per market")

        by_role = f.groupby(["role", "market"], as_index=False)["jobs_count"].sum()
        order = by_role.groupby("role")["jobs_count"].sum().sort_values().index.tolist()
        fig = px.bar(
            by_role, x="jobs_count", y="role", color="market", orientation="h",
            category_orders={"role": order}, color_discrete_sequence=COLORWAY,
            title="Jobs by role and market", labels={"jobs_count": "Jobs", "role": ""},
        )
        with c2:
            show(fig, 520)
            source_tag("Dataset: fact_market_demand ⨝ dim_role · filtered selection")

        c3, c4 = st.columns([1, 1.5])
        by_src = f.groupby("source", as_index=False)["jobs_count"].sum().sort_values("jobs_count", ascending=False)
        with c3:
            donut(
                "Jobs by source",
                [(s, v, [BLUE, SAND, LAV, TEAL][i % 4]) for i, (s, v) in enumerate(zip(by_src["source"], by_src["jobs_count"]))],
                center_label="job postings", height=400,
            )
            source_tag("Dataset: fact_market_demand ⨝ dim_market_source")
        top_c = (
            f[f["country"] != "Global"].groupby("country", as_index=False)["jobs_count"].sum()
            .sort_values("jobs_count", ascending=False).head(12).sort_values("jobs_count")
        )
        with c4:
            if top_c.empty:
                st.info("Only global (AI Jobs) postings are selected - no country breakdown is available.")
            else:
                fig = px.bar(
                    top_c, x="jobs_count", y="country", orientation="h", text_auto=True,
                    title="Top countries by job postings (AI Jobs 'Global' excluded)",
                    labels={"jobs_count": "Jobs", "country": ""},
                )
                fig.update_traces(
                    textposition="outside", cliponaxis=False,
                    marker=dict(color=top_c["jobs_count"], colorscale=[[0, "#2F5E6B"], [0.6, BLUE], [1, TEAL]],
                                line=dict(width=0)),
                )
                show(fig, 400)
                source_tag("Dataset: fact_market_demand ⨝ dim_market_source · Global rows excluded")

        st.subheader("Where the jobs are")
        loc = (
            f[f["country"] != "Global"].groupby(["location", "country"], as_index=False)["jobs_count"].sum()
            .sort_values("jobs_count", ascending=False).head(15).sort_values("jobs_count")
        )
        if loc.empty:
            st.info("Only global (AI Jobs) postings are selected - they are remote, with no city-level locations to show.")
        else:
            fig = px.bar(
                loc, x="jobs_count", y="location", color="country", orientation="h", text_auto=True,
                color_discrete_sequence=COLORWAY, title="Top locations by job postings (names as written in the source)",
                labels={"jobs_count": "Jobs", "location": ""},
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            show(fig, max(420, 28 * len(loc) + 110))
            source_tag("Dataset: fact_market_demand ⨝ dim_market_source · Global (AI Jobs) rows are remote and excluded here")

        demand_table = (
            f[["role_name", "market", "country", "location", "source", "jobs_count"]]
            .assign(location=lambda d: d["location"].fillna("Not specified"))
            .sort_values("jobs_count", ascending=False)
        )
        st.download_button(
            "Download filtered demand CSV",
            data=demand_table.to_csv(index=False).encode("utf-8-sig"),  # utf-8-sig keeps Arabic readable in Excel
            file_name="filtered_market_demand.csv", mime="text/csv", key="dl_demand",
        )
        show_df(demand_table)
        source_tag(f"Dataset: fact_market_demand ⨝ dim_role, dim_market_source · {len(demand_table):,} rows after filters")

    st.subheader("Key insights")
    ins = []
    role_tot = market.groupby("role")["jobs_count"].sum().sort_values(ascending=False)
    ins.append(
        f"<b>{role_tot.index[0]}</b> is the most advertised role family with {int(role_tot.iloc[0]):,} postings "
        f"({role_tot.iloc[0] / total_jobs_all:.0%} of all jobs)."
    )
    eg = int(market.loc[market["market"] == "Egypt", "jobs_count"].sum())
    ins.append(
        f"Only <b>{eg:,}</b> postings ({eg / total_jobs_all:.0%}) are Egyptian; the rest come from other Arab "
        "countries and the global AI jobs dataset - read cross-market comparisons as indicative."
    )
    ins.append(
        f"Skill information exists for only <b>{n_covered} of {n_roles_market}</b> roles, covering "
        f"{covered_jobs:,} postings ({covered_jobs / total_jobs_all:.0%} of all jobs)."
    )
    comp = gap[(gap["status"].isin([S_POS, S_NEG])) & (gap["total_candidates"] >= min_n)]
    if not comp.empty:
        r = comp.loc[comp["skill_gap_pct"].idxmax()]
        ins.append(
            f"Largest measured gap in the {ctype} cohort (roles with at least {min_n} students): "
            f"<b>{r['skill']}</b> for {r['role']} - demand {r['market_demand_pct']:.0f}% vs supply "
            f"{r['talent_supply_pct']:.0f}% (n = {int(r['total_candidates'])} students)."
        )
    for idx, t in enumerate(ins, start=1):
        st.markdown(
            f'<div class="insight" style="animation: fadeUp {0.35 + idx*0.1:.2f}s ease-out both;">'
            f'<span class="insight-tag">Signal 0{idx}</span>{t}</div>',
            unsafe_allow_html=True,
        )

# ============================================================================= SKILLS
with tabs[1]:
    scope(
        f"<b>Data scope:</b> <code>fact_role_skills</code> with <code>dim_role</code> and <code>dim_skill</code> "
        f"(grain: role × skill). Skill data exists for only <b>{n_covered} of {n_roles_market}</b> roles. "
        "<code>jobs_with_skill</code> counts postings inside those roles only - it is <b>not</b> total market demand for a skill."
    )
    if not covered_roles:
        st.info("No skill rows were found in the loaded `fact_role_skills` table.")
    else:
        kpis([
            {"label": "Roles with skill data", "value": f"{n_covered} of {n_roles_market}",
             "sub": "the other roles are unavailable, not zero"},
            {"label": "Postings in covered roles", "value": float(covered_jobs), "sub": "one total per role, not summed over rows"},
            {"label": "Distinct skills", "value": float(rskills["skill"].nunique())},
            {"label": "Role × skill rows", "value": float(len(rskills))},
        ])

        c1, c2 = st.columns([1, 1.6])
        with c1:
            donut(
                "Roles with skill data",
                [("Skill data available", n_covered, TEAL), ("Skill data unavailable", n_roles_market - n_covered, SAND)],
                center_label="roles", height=400,
            )
            source_tag("Dataset: fact_role_skills vs fact_market_demand (role list)")
        agg = rskills.groupby("skill", as_index=False).agg(
            jobs_with_skill=("jobs_with_skill", "sum"), roles=("role", "nunique"))
        agg["pct_of_covered_jobs"] = (agg["jobs_with_skill"] / covered_jobs * 100).round(1) if covered_jobs else np.nan
        top_n_all = c2.slider("Top N skills", 5, 30, 15, key="top_all")
        agg_top = agg.nlargest(top_n_all, "jobs_with_skill").sort_values("jobs_with_skill")
        fig = px.bar(
            agg_top, x="jobs_with_skill", y="skill", orientation="h", text_auto=True,
            hover_data={"roles": True, "pct_of_covered_jobs": True},
            color="jobs_with_skill", color_continuous_scale=[[0, "#2F5E6B"], [0.55, BLUE], [1, TEAL]],
            title=f"Most mentioned skills across the {n_covered} covered roles",
            labels={"jobs_with_skill": "Postings mentioning the skill", "skill": ""},
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_coloraxes(showscale=False)
        with c2:
            show(fig, max(400, 26 * len(agg_top) + 110))
            source_tag(f"Dataset: fact_role_skills · covers {n_covered} roles / {covered_jobs:,} postings only")

        st.subheader("Skills by job role")
        in_cov = set(covered_roles)

        def role_opt(r_):
            return r_ if r_ in in_cov else f"{r_}  ·  skill data unavailable"

        default_role = "Data Engineer" if "Data Engineer" in market_roles else market_roles[0]
        c1, c2 = st.columns([1.3, 1])
        role = c1.selectbox("Role", market_roles, index=market_roles.index(default_role), format_func=role_opt)
        top_n = c2.slider("Top N skills", 5, 30, 15, key="top_role")
        if role not in in_cov:
            note(
                f"<b>Skill data unavailable</b> for <b>{role}</b>. The dataset has no skill information for this role. "
                "That says nothing about whether the role needs skills, so it is not shown as zero.",
                "warn",
            )
        else:
            r = rskills[rskills["role"] == role].nlargest(top_n, "market_demand_pct").sort_values("market_demand_pct")
            n_jobs = int(role_jobs.loc[role])
            fig = px.bar(
                r, x="market_demand_pct", y="skill", orientation="h", text_auto=".0f",
                hover_data={"jobs_with_skill": True}, color="market_demand_pct",
                color_continuous_scale=[[0, "#2F5E6B"], [0.55, BLUE], [1, TEAL]],
                title=f"{role}: share of its postings mentioning each skill (n = {n_jobs:,} jobs)",
                labels={"market_demand_pct": "% of role's jobs", "skill": ""},
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            fig.update_coloraxes(showscale=False)
            show(fig, max(400, 26 * len(r) + 110))
            source_tag(f"Dataset: fact_role_skills · role = {role} · {len(rskills[rskills['role'] == role])} skill rows")

        st.subheader("Compare roles")
        pick = st.multiselect(
            "Roles to compare (only roles with skill data)", covered_roles,
            default=[x for x in ["Data Engineer", "Data Analyst & Science", "AI / ML Engineer"] if x in covered_roles],
        )
        if len(pick) >= 2:
            sub = rskills[rskills["role"].isin(pick)]
            piv = sub.pivot_table(index="skill", columns="role", values="market_demand_pct", aggfunc="max")
            top_sk = piv.max(axis=1).nlargest(18).index
            heat = piv.loc[top_sk]  # blanks stay blank: not listed for that role, never converted to 0
            fig = px.imshow(
                heat, text_auto=".0f", aspect="auto",
                color_continuous_scale=[[0, CARD], [0.5, "#3E6F8F"], [1, TEAL]],
                title="Skill demand heatmap (% of the role's postings)",
            )
            fig.update_coloraxes(showscale=False)
            show(fig, max(420, 28 * len(heat) + 120))
            source_tag("Dataset: fact_role_skills · a blank cell means the skill is not in that role's list (unknown), not 0")
            shared = [s for s in piv.index if piv.loc[s].notna().all()]
            if shared:
                st.markdown("**Skills listed in all selected roles:** " + ", ".join(sorted(shared)))
        else:
            st.info("Pick at least two roles to compare.")

        with st.expander("Skill-data coverage for every role"):
            cov = pd.DataFrame({"Role": market_roles})
            cov["Skill rows"] = cov["Role"].map(lambda r_: str(int((rskills["role"] == r_).sum())) if r_ in in_cov else "Skill data unavailable")
            cov["Postings in role (skills table)"] = cov["Role"].map(lambda r_: f"{int(role_jobs.loc[r_]):,}" if r_ in in_cov else "Skill data unavailable")
            show_df(cov)

# ============================================================================= GAP
with tabs[2]:
    scope(
        f"<b>Data scope:</b> <code>{gap_table}</code> with <code>dim_role</code> and <code>dim_skill</code> "
        f"(grain: role × skill). <b>{ctype.upper()} cohort only</b> - real and synthetic are never combined. "
        "Gap = demand % − supply %, computed only when both are known; N/A is never treated as 0."
    )
    note(
        "<b>Gap = market demand % − student supply %.</b> Positive = the market asks for it more than the cohort has it. "
        "A gap exists only when the skill was in the survey form <i>and</i> the role has job data."
    )
    cnt = gap["status"].value_counts()
    donut(
        f"What each {ctype} skill row means",
        [(s, int(cnt.get(s, 0)), STATUS_COLOR[s]) for s in (S_POS, S_NEG, S_NODATA, S_UNMEAS)],
        center_label="role × skill rows", height=330,
    )
    source_tag(f"Dataset: {gap_table} · statuses derived from `measured`, `has_job_data` and `skill_gap_pct`")

    comp = gap[gap["status"].isin([S_POS, S_NEG]) & (gap["total_candidates"] >= min_n)]
    roles_ok = sorted(comp["role"].unique())
    if not roles_ok:
        st.info(f"No role has at least {min_n} students together with job data in this cohort. Lower the minimum in the sidebar.")
    else:
        sel = st.multiselect("Roles", roles_ok, default=roles_ok)
        g = comp[comp["role"].isin(sel)]
        per_role = g.groupby("role")["total_candidates"].max() if not g.empty else pd.Series(dtype=float)
        kpis([
            {"label": "Roles compared", "value": float(len(sel))},
            {"label": "Computed gaps", "value": float(len(g)), "sub": "role × skill pairs"},
            {"label": "Demand > supply", "value": float((g["skill_gap_pct"] > 0).sum()),
             "ring": float((g["skill_gap_pct"] > 0).mean()) if len(g) else 0, "sub": "pairs with a positive gap"},
            {"label": "Students per role (min-max)",
             "value": f"{int(per_role.min())}-{int(per_role.max())}" if len(per_role) else None},
        ])
        if not g.empty:
            top = g.reindex(g["skill_gap_pct"].abs().sort_values(ascending=False).index).head(20).sort_values("skill_gap_pct")
            labels = (top["role"] + " · " + top["skill"] + "  (n=" + top["total_candidates"].astype(int).astype(str) + ")").tolist()
            xs, ys = [], []
            for lab, s, d in zip(labels, top["talent_supply_pct"], top["market_demand_pct"]):
                xs += [s, d, None]
                ys += [lab, lab, None]
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#3A4A5C", width=4),
                                     hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=top["talent_supply_pct"], y=labels, mode="markers", name="Student supply",
                                     marker=dict(color=TEAL, size=12, line=dict(color=BG, width=1.5))))
            fig.add_trace(go.Scatter(x=top["market_demand_pct"], y=labels, mode="markers", name="Market demand",
                                     marker=dict(color=SAND, size=12, line=dict(color=BG, width=1.5))))
            fig.update_layout(title="Demand vs supply (largest absolute gaps)", xaxis_title="% of postings / % of students")
            show(fig, max(450, 30 * len(top) + 120))
            source_tag(f"Dataset: {gap_table} · only rows with a computed gap · roles with at least {min_n} students")

            bar = g.sort_values("skill_gap_pct").tail(25)
            fig = px.bar(
                bar, x="skill_gap_pct", y=bar["role"] + " · " + bar["skill"], orientation="h",
                color=np.where(bar["skill_gap_pct"] > 0, "Demand > supply", "Supply >= demand"),
                color_discrete_map={"Demand > supply": CORAL, "Supply >= demand": SKY},
                title="Skill gap in percentage points", labels={"skill_gap_pct": "Gap (pp)", "y": ""},
            )
            fig.add_vline(x=0, line_dash="dash", line_color=MUTED)
            show(fig, max(420, 26 * len(bar) + 110))
            source_tag(f"Dataset: {gap_table} · gap = market_demand_pct − talent_supply_pct")

    st.subheader("Skills the survey form did not measure")
    nm = gap[gap["status"] == S_UNMEAS][["role", "skill"]].copy()
    if nm.empty:
        st.info("Every skill row in this cohort was measured.")
    else:
        dem = rskills[["role", "skill", "market_demand_pct"]].rename(columns={"market_demand_pct": "demand_from_role_skills"})
        nm = nm.merge(dem, on=["role", "skill"], how="left")  # same grain: role x skill
        nm["Student supply"] = "Unknown (not in form)"
        nm["Market demand %"] = nm["demand_from_role_skills"].map(lambda v: "N/A" if pd.isna(v) else f"{v:.1f}")
        show_df(nm[["role", "skill", "Market demand %", "Student supply"]].sort_values(["role", "skill"]))
        st.caption("Supply is unknown (NULL), not zero - the form had no option for these skills. "
                   "Demand shown comes from fact_role_skills when the role has skill data, otherwise N/A.")

    with st.expander("Skills students hold where demand is unknown"):
        held = gap[gap["status"] == S_NODATA]
        summ = (
            held.groupby("role").agg(skills=("skill", "nunique"), students=("total_candidates", "max"))
            .reset_index().sort_values("students", ascending=False)
        )
        show_df(summ)
        st.caption("Demand is unknown for these skills: either the role has no skill data at all, or the skill is not listed "
                   "for the role in fact_role_skills. No gap can be computed. This is a data gap, not evidence that the "
                   "market does not need the skill. The source label for these rows reads 'not demanded in this role'; "
                   "the dashboard shows it as unknown.")

    with st.expander("Full audit table"):
        audit = gap[["role", "skill", "total_candidates", "total_jobs", "market_demand_pct",
                     "talent_supply_pct", "skill_gap_pct", "status", "gap_status_label"]].copy()
        for c in ("market_demand_pct", "talent_supply_pct", "skill_gap_pct"):
            audit[c] = audit[c].map(lambda v: "N/A" if pd.isna(v) else round(float(v), 2))
        show_df(audit.rename(columns={"status": "dashboard_status", "gap_status_label": "source_label"}))

# ============================================================================= TALENT
with tabs[3]:
    scope(
        f"<b>Data scope:</b> <code>fact_talent_cohort</code> with <code>dim_role</code> and <code>dim_cohort</code> "
        f"(grain: role × cohort group). <b>{ctype.upper()} cohort only</b>. Self-reported survey data; "
        "missing text values appear as <i>Not specified</i>."
    )
    if tal.empty:
        st.info("No talent records for this cohort.")
    else:
        total = cohort_n(ctype)
        ready = wmean(tal["avg_readiness"], tal["talent_count"])
        kpis([
            {"label": "Students in cohort", "value": float(total), "sub": "cohort_total_talent (one value)"},
            {"label": "Weighted readiness (1-5)", "value": None if pd.isna(ready) else round(ready, 2),
             "decimals": 2, "ring": None if pd.isna(ready) else ready / 5, "sub": "talent-weighted average"},
            {"label": "Governorates", "value": float(tal["governorate"].nunique())},
            {"label": "Target roles", "value": float(tal["role"].nunique())},
        ])

        gov = tal.groupby("governorate")["talent_count"].sum().sort_values(ascending=False)
        top_share = gov.iloc[0] / gov.sum()
        if is_real and top_share > 0.4:
            note(
                f"<b>Sample bias:</b> {top_share:.0%} of real respondents are from <b>{gov.index[0]}</b>. "
                "Results describe this sample, not all students in Egypt.",
                "warn",
            )

        c1, c2 = st.columns(2)
        by_role = tal.groupby("role", as_index=False)["talent_count"].sum().sort_values("talent_count")
        fig = px.bar(by_role, x="talent_count", y="role", orientation="h", text_auto=True,
                     title="Students by target role", labels={"talent_count": "Students", "role": ""})
        fig.update_traces(textposition="outside", cliponaxis=False, marker_color=TEAL)
        with c1:
            show(fig, 440)
            source_tag(f"Dataset: fact_talent_cohort · {ctype} · talent_count summed per role")

        lvl = tal.groupby("skill_level", as_index=False)["talent_count"].sum().sort_values("talent_count", ascending=False)
        with c2:
            donut(
                "Self-rated skill level",
                [(l, v, COLORWAY[i % len(COLORWAY)]) for i, (l, v) in enumerate(zip(lvl["skill_level"], lvl["talent_count"]))],
                center_label="students", height=440,
            )
            source_tag(f"Dataset: fact_talent_cohort ⨝ dim_cohort · {ctype}")

        c3, c4 = st.columns(2)
        g10 = gov.head(10).reset_index().sort_values("talent_count")
        fig = px.bar(g10, x="talent_count", y="governorate", orientation="h", text_auto=True,
                     title="Students by governorate (top 10)", labels={"talent_count": "Students", "governorate": ""})
        fig.update_traces(textposition="outside", cliponaxis=False, marker_color=BLUE)
        with c3:
            show(fig, 420)
            source_tag(f"Dataset: fact_talent_cohort ⨝ dim_cohort · {ctype}")

        rows = []
        for role_name, grp in tal.groupby("role"):
            rows.append({"role": role_name, "students": int(grp["talent_count"].sum()),
                         "readiness": wmean(grp["avg_readiness"], grp["talent_count"])})
        rr = pd.DataFrame(rows)
        rr = rr[rr["students"] >= min_n].sort_values("readiness")
        with c4:
            if rr.empty:
                st.info(f"No role has at least {min_n} students.")
            else:
                fig = px.bar(rr, x="readiness", y=rr["role"] + "  (n=" + rr["students"].astype(str) + ")",
                             orientation="h", text_auto=".2f", title="Readiness by role (weighted, 1-5)",
                             labels={"readiness": "Readiness", "y": ""})
                fig.update_traces(textposition="outside", cliponaxis=False, marker_color=SAGE)
                fig.update_xaxes(range=[0, 5.4])
                show(fig, 420)
                source_tag(f"Dataset: fact_talent_cohort · roles with at least {min_n} students")

        with st.expander("Sample learning methods & challenges (one example text per group - not full counts)"):
            cols = ["role", "governorate", "skill_level", "talent_count", "avg_readiness",
                    "sample_learning_methods", "sample_biggest_challenges"]
            show_df(tal[[c for c in cols if c in tal.columns]])

# ============================================================================= DATA QUALITY
with tabs[4]:
    scope(
        "<b>Data scope:</b> <code>data_quality_log</code> plus counts computed from the loaded files. "
        "Every number in this dashboard is built only from the available data shown here."
    )
    log_rows = dict(zip(dq["dataset_name"].astype(str), pd.to_numeric(dq["row_count"], errors="coerce")))
    log_notes = dict(zip(dq["dataset_name"].astype(str), dq["notes"].astype(str)))
    _alias = {v: k for k, v in LOG_NAME.items()}  # accept both star names and old gold_* names

    def _log(d, name, default=None):
        return d.get(name, d.get(LOG_NAME.get(name, name), d.get(_alias.get(name, name), default)))

    talent_note = _log(log_notes, "fact_talent_cohort", "")
    mm = re.search(r"(\d+)\s+valid responses before exclusions,\s*(\d+)\s+excluded", talent_note)
    valid_resp = int(mm.group(1)) if mm else None
    excluded_resp = int(mm.group(2)) if mm else None

    total_missing = int(sum(int(raw[n].isna().sum().sum()) for n in SCHEMA if n != "data_quality_log"))
    kpis([
        {"label": "Fact rows available", "value": float(sum(len(raw[n]) for n in FACTS)), "sub": f"{len(FACTS)} fact tables combined"},
        {"label": "Roles with job data", "value": float(n_roles_market), "sub": f"{n_covered} have skill data"},
        {"label": "Missing values", "value": float(total_missing), "sub": "NULL cells across tables"},
        {"label": "Excluded responses", "value": float(excluded_resp) if excluded_resp is not None else None,
         "sub": f"of {valid_resp} responses before exclusions" if mm else "see the log notes"},
    ])

    rows = []
    for name in SCHEMA:
        df_ = raw[name]
        rk = int(df_["role_key"].nunique()) if "role_key" in df_.columns else None
        lg = _log(log_rows, name)
        rows.append({
            "Table": name, "Grain": SCHEMA[name][1], "Source": "uploaded" if name in overrides else "default file",
            "Rows (loaded)": len(df_), "Rows (logged)": None if lg is None or pd.isna(lg) else int(lg),
            "Roles covered": rk if rk is not None else "-", "NULL cells": int(df_.isna().sum().sum()),
        })
    t = pd.DataFrame(rows)
    t["Match"] = np.where(t["Rows (logged)"].isna(), "not logged",
                          np.where(t["Rows (loaded)"] == t["Rows (logged)"], "Exact Match", "Differs"))
    show_df(t)
    source_tag("Row counts are computed from the loaded files and compared with data_quality_log where it has an entry.")

    log_cov = re.search(r"covers\s+(\d+)\s+of\s+(\d+)\s+roles", _log(log_notes, "fact_role_skills", ""))
    if log_cov and int(log_cov.group(1)) != n_covered:
        note(
            f"<b>Check this:</b> <code>data_quality_log</code> says the skills table covers {log_cov.group(1)} of "
            f"{log_cov.group(2)} roles, but the loaded <code>fact_role_skills</code> covers <b>{n_covered}</b>. "
            "The dashboard always uses the loaded file.",
            "warn",
        )

    st.subheader("Missing data")
    meaning = {
        "skill_gap_pct": "Gap not computable (N/A) - never treated as 0",
        "market_demand_pct": "Demand unknown (N/A) - never treated as 0",
        "talent_supply_pct": "Supply unknown (N/A) - never treated as 0",
        "sample_biggest_challenges": "Shown as 'Not specified'",
        "sample_learning_methods": "Shown as 'Not specified'",
    }
    miss = []
    for name in SCHEMA:
        if name == "data_quality_log":
            continue
        nulls = raw[name].isna().sum()
        for col, n_ in nulls[nulls > 0].items():
            miss.append({"Table": name, "Column": col, "NULL cells": int(n_),
                         "How the dashboard treats it": meaning.get(col, "Left as missing")})
    if miss:
        show_df(pd.DataFrame(miss))
    else:
        st.info("No missing values were found in the loaded tables.")

    if mm:
        st.markdown(
            f'<div class="insight"><span class="insight-tag">Excluded responses</span>'
            f"{valid_resp} survey responses before exclusions, <b>{excluded_resp}</b> excluded "
            f"(unclear or empty role), leaving {valid_resp - excluded_resp} in the dashboard. Excluded rows are not part of any chart.</div>",
            unsafe_allow_html=True,
        )

    with st.expander("Join integrity checks"):
        show_df(pd.DataFrame(join_checks))
        st.caption("Each fact table is joined to its dimensions with many-to-one lookups, so the grain (row count) "
                   "and the SUM(jobs_count) must not change.")

    with st.expander("Table grain and join rules"):
        st.markdown(
            "- **fact_market_demand** → `dim_role` (role_key), `dim_market_source` (market_source_key)\n"
            "- **fact_role_skills** → `dim_role`, `dim_skill` (skill_key)\n"
            "- **fact_talent_cohort** → `dim_role`, `dim_cohort` (cohort_key)\n"
            "- **fact_skill_gap_real / synthetic** → `dim_role`, `dim_skill`\n"
            "- `total_role_jobs` and `cohort_total_talent` repeat on every detail row, so they are read once per group and never summed.\n"
            "- Real and synthetic tables are never joined or stacked together."
        )

    st.subheader("Known limitations")
    real_tal = talent[talent.cohort_type == "real"]
    lim = [f"Skill data covers {n_covered} of {n_roles_market} roles; the other roles show <i>Skill data unavailable</i>, not zero."]
    if not real_tal.empty:
        rg = real_tal.groupby("governorate")["talent_count"].sum().sort_values(ascending=False)
        big_roles = real_tal.groupby("role")["talent_count"].sum()
        lim += [
            f"Real survey is small (n = {n_real}) and concentrated in {rg.index[0]} ({rg.iloc[0] / rg.sum():.0%}).",
            f"Only {int((big_roles >= 5).sum())} target roles have 5+ real students; smaller roles are hidden from gap charts.",
        ]
    lim += [
        "Job skills come mainly from the AI Jobs dataset (global); ArabJobs ads do not list skills.",
        "Several in-demand data-engineering skills (Spark, Airflow, dbt, ETL) were not options in the survey form.",
        "Synthetic data is generated for pipeline testing and is always shown separately.",
        "The 'Engineering' role mixes AI-engineering ads with civil/mechanical ads.",
        "Salary is excluded from this dashboard.",
    ]
    for idx, t_ in enumerate(lim, start=1):
        st.markdown(
            f'<div class="insight" style="animation: fadeUp {0.35 + idx*0.08:.2f}s ease-out both;">'
            f'<span class="insight-tag">Note 0{idx}</span>{t_}</div>',
            unsafe_allow_html=True,
        )

    with st.expander("data_quality_log (as reported)"):
        show_df(dq)

st.caption("Labor Market Intelligence Platform · analytics are limited to the coverage of the underlying datasets.")
