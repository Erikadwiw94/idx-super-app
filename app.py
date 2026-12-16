import streamlit as st
import os
import re

try:
    import utils.global_patch  # optional
except Exception:
    pass

st.set_page_config(
    page_title="IDX Super Terminal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ===== CSS: Dark Theme + Mobile =====
st.markdown("""
<style>
.stApp { background-color: #0a0a0a; }
[data-testid="stSidebar"] {
    background-color: #0f0f0f;
    border-right: 1px solid #1f1f1f;
}
[data-testid="stSidebar"] * { color: #e5e5e5; }
[data-testid="stSidebar"] h3 {
    color: #888 !important;
    font-size: 0.75rem !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
[data-testid="stMetric"] {
    background-color: #141414;
    border: 1px solid #1f1f1f;
    border-radius: 12px;
    padding: 1rem;
}
h1 { color: #ffffff !important; font-weight: 700 !important; }
h2 { color: #e5e5e5 !important; }
h3 { color: #cccccc !important; }
.stButton > button {
    background-color: #1a1a1a;
    color: #e5e5e5;
    border: 1px solid #2a2a2a;
    border-radius: 8px;
}
.stButton > button:hover {
    background-color: #242424;
    border-color: #3a3a3a;
}
.stButton > button[kind="primary"] {
    background-color: #ffffff;
    color: #000000;
    font-weight: 600;
}
.stTextInput input, .stTextArea textarea, .stNumberInput input {
    background-color: #1a1a1a !important;
    color: #e5e5e5 !important;
    border: 1px solid #2a2a2a !important;
}
[data-baseweb="select"] > div {
    background-color: #1a1a1a !important;
    color: #e5e5e5 !important;
}
#MainMenu, footer, header { visibility: hidden; }

@media (max-width: 768px) {
    .block-container { padding: 1rem !important; }
    h1 { font-size: 1.8rem !important; }
    h2 { font-size: 1.4rem !important; }
    [data-testid="column"] {
        width: 100% !important;
        flex: 1 1 100% !important;
        min-width: 100% !important;
    }
    .stButton > button { width: 100% !important; padding: 12px !important; }
    .js-plotly-plot { height: 400px !important; }
}
</style>
""", unsafe_allow_html=True)

PAGES_DIR = "pages"

# ===== Mapping nomor file -> section =====
SECTIONS = {
    "🏠 Utama": ["00", "36", "93", "97", "35", "59", "37"],
    "📊 Screener & Analisis": ["01", "02", "03", "04", "05", "30", "31", "32", "39", "40", "57", "92", "38"],
    "🕵️ Bandarmology": ["06", "08", "09", "50", "51", "53", "64", "75", "90"],
    "📈 Backtest & Trading": ["10", "34", "65", "72", "78", "85"],
    "📰 Berita & Market": ["12", "13", "14", "22", "23", "61", "70", "73", "77"],
    "🧠 AI & MCP": ["15", "16", "17", "18", "19", "91", "96"],
    "📥 Data & Import": ["26", "27", "54", "55", "56", "60", "68", "76", "99"],
    "🎨 Showcase & Live Apps": ["20", "28", "29", "33", "62", "63", "66", "67", "71", "79", "80", "81", "82", "83", "88", "94", "95"],
}

files = sorted([
    f for f in os.listdir(PAGES_DIR)
    if f.endswith(".py") and not f.startswith("_")
])

by_num = {}
others = []
for f in files:
    m = re.match(r'^(\d+)_(.*)\.py$', f)
    if m:
        by_num[m.group(1)] = f
    else:
        others.append(f)

def make_page(fname):
    stem = fname[:-3]
    m = re.match(r'^(\d+)_(.*)$', stem)
    icon = "📄"
    title = stem
    if m:
        title = m.group(2)
        parts = title.split("_", 1)
        if len(parts) == 2 and len(parts[0]) <= 3 and not parts[0].isalnum():
            icon = parts[0]
            title = parts[1]
    title = title.replace("_", " ").strip() or stem
    return st.Page(f"{PAGES_DIR}/{fname}", title=title, icon=icon)

sections = {}
assigned = set()
for sec_name, nums in SECTIONS.items():
    items = []
    for n in nums:
        if n in by_num:
            f = by_num[n]
            items.append(make_page(f))
            assigned.add(f)
    if items:
        sections[sec_name] = items

remaining = [f for f in files if f not in assigned]
if remaining:
    sections["📦 Lainnya"] = [make_page(f) for f in remaining]

pg = st.navigation(sections, position="sidebar", expanded=True)
pg.run()
