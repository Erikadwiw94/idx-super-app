import streamlit as st
import os

st.markdown("""
<style>
    .hero {
        background: linear-gradient(135deg, #00c853 0%, #009624 100%);
        padding: 2.5rem; border-radius: 20px; margin-bottom: 2rem;
        text-align: center; color: white;
    }
    .hero h1 { font-size: 3rem; margin: 0; font-weight: 800; }
    .hero p { font-size: 1.1rem; margin-top: 0.5rem; opacity: 0.9; }
    .metric-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 2rem; }
    .metric-box {
        background: #1e2130; padding: 1.5rem; border-radius: 12px;
        text-align: center; border: 1px solid #2a2f3f;
    }
    .metric-box .value { font-size: 2.5rem; font-weight: 800; color: #00c853; }
    .metric-box .label { font-size: 0.9rem; color: #8b92a8; text-transform: uppercase; letter-spacing: 1px; }
    .category-header {
        font-size: 1.5rem; font-weight: 700; color: #00c853;
        margin: 2rem 0 1rem 0; padding-bottom: 0.5rem; border-bottom: 2px solid #00c853;
    }
    /* Card link hijau */
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-left: 4px solid #00c853 !important;
        background: #1e2130 !important;
        border-radius: 10px !important;
    }
    /* Tombol page_link */
    [data-testid="stPageLink"] a {
        color: #00c853 !important;
        font-weight: 600 !important;
        text-decoration: none !important;
        border: 1px solid #00c853;
        border-radius: 6px;
        padding: 0.35rem 0.8rem;
        display: inline-block;
    }
    [data-testid="stPageLink"] a:hover {
        background: #00c853;
        color: #000 !important;
    }
    .footer { text-align: center; color: #8b92a8; padding: 2rem 0 1rem 0; font-size: 0.85rem; }
    @media (max-width: 768px) {
        .metric-grid { grid-template-columns: repeat(2, 1fr); }
        .hero h1 { font-size: 2rem; }
    }
</style>
""", unsafe_allow_html=True)

PAGES_DIR = "/home/server/idx-super-app/pages"
try:
    n_pages = len([f for f in os.listdir(PAGES_DIR) if f.endswith(".py") and not f.startswith("_")])
except Exception:
    n_pages = 0

# === HERO ===
st.markdown(f"""
<div class="hero">
    <h1>⚡ IDX SUPER TERMINAL</h1>
    <p>Platform Analisis Saham Indonesia Terpadu</p>
    <p style="font-size: 0.95rem; opacity: 0.85; margin-top: 1rem;">
        {n_pages} Halaman • 79+ Open Source Projects • 8 Kategori
    </p>
</div>
""", unsafe_allow_html=True)

# === METRIC GRID ===
st.markdown(f"""
<div class="metric-grid">
    <div class="metric-box"><div class="value">963</div><div class="label">Saham IDX</div></div>
    <div class="metric-box"><div class="value">{n_pages}</div><div class="label">Halaman Web</div></div>
    <div class="metric-box"><div class="value">79+</div><div class="label">Open Source</div></div>
    <div class="metric-box"><div class="value">113</div><div class="label">Indikator</div></div>
</div>
""", unsafe_allow_html=True)

# === SECTIONS: card bisa diklik ===
sections_info = [
    ("🏠 Utama", [
        ("pages/00_🏠_Home.py", "🏠 Home", "Landing page & overview"),
        ("pages/36_✅_System_Health_Check.py", "✅ System Health Check", "Cek status semua halaman"),
        ("pages/93_🩺_Health_Check.py", "🩺 Health Check (Detailed)", "Scan syntax + service eksternal"),
        ("pages/97_🔍_Audit_Parameters.py", "🔍 Audit Parameters", "Scan semua parameter halaman"),
        ("pages/35_🏢_Project_Hub.py", "🏢 Project Hub", "Detail semua proyek"),
        ("pages/59_📂_All_Projects.py", "📂 All Projects", "Daftar lengkap proyek"),
        ("pages/37_Developer_SDK.py", "📘 Developer SDK", "SDK & dokumentasi"),
    ]),
    ("📊 Screener & Analisis", [
        ("pages/01_📊_Screener.py", "📊 Screener", "Filter 900+ saham dengan RSI, MA, fundamental"),
        ("pages/02_⚡_Ultimate_Analyzer.py", "⚡ Ultimate Analyzer", "Analisis komprehensif: teknikal + fundamental + bandar + sentimen"),
        ("pages/03_📉_Pro_Technical.py", "📉 Pro Technical", "Candlestick + 14 indikator teknikal"),
        ("pages/04_🔢_Dashboard_Angka.py", "🔢 Dashboard Angka", "Statistik pasar & metrik utama"),
        ("pages/05_📈_Multi_Stock.py", "📈 Multi Stock", "Komparasi multi-saham & korelasi"),
        ("pages/30_📊_Fundamental_UI.py", "📊 Fundamental UI", "Screening fundamental"),
        ("pages/31_📊_Stock_Analyst.py", "📊 Stock Analyst", "Analisis teknikal & fundamental"),
        ("pages/32_📈_Saham_Analyze.py", "📈 Saham Analyze", "Analisis mendalam per saham"),
        ("pages/39_All_Indicators.py", "🔢 All Indicators", "113 indikator teknikal"),
        ("pages/40_All_Indicators_Table.py", "📊 All Indicators Table", "Tabel 113 indikator"),
        ("pages/57_🎯_Super_Screener_74.py", "🎯 Super Screener 74", "Evaluasi 74 kriteria (Veto / Wajib / Ideal)"),
        ("pages/92_🎯_Master_Analysis.py", "🎯 Master Analysis", "One ticker, all insights (6 tab paralel)"),
        ("pages/38_Quant_Research.py", "🔬 Quant Research", "Riset kuantitatif"),
    ]),
    ("🕵️ Bandarmology", [
        ("pages/06_🕵️_Bandar_OBV.py", "🕵️ Bandar OBV", "Deteksi akumulasi/distribusi via On-Balance Volume"),
        ("pages/08_🕵️_Bandar_Accumulation.py", "🕵️ Bandar Accumulation", "Bandar Score untuk 958 saham"),
        ("pages/09_💰_Broker_Summary.py", "💰 Broker Summary", "Top broker net buy/sell harian"),
        ("pages/50_🗄️_IDX_Broker_Summary.py", "🗄️ IDX Broker Summary", "Broker summary dari data IDX resmi"),
        ("pages/51_Bandar_Summary_Live.py", "📊 Bandar Summary Live", "Monitor broker flow terkini"),
        ("pages/53_KTBKNIDX.py", "📊 KTBKNIDX", "Analisis KTBK"),
        ("pages/64_🕵️_Smart_Money_Research.py", "🕵️ Smart Money Research", "Riset akumulasi 7 hari (PDF + Excel)"),
        ("pages/75_🕵️_Bandar_Analysis_v2.py", "🕵️ Bandar Analysis v2", "Analisis bandar alternatif"),
        ("pages/90_💼_Broker_Summary_Harian.py", "💼 Broker Summary Harian", "Broker summary harian"),
    ]),
    ("📈 Backtest & Trading", [
        ("pages/10_⚙️_Backtest_MA.py", "⚙️ Backtest MA", "Uji strategi Moving Average Crossover"),
        ("pages/34_🎯_Saftrade.py", "🎯 Saftrade", "Simulasi & monitoring trading"),
        ("pages/65_💸_DCF_Valuation.py", "💸 DCF Valuation", "Kalkulator harga wajar (Discounted Cash Flow)"),
        ("pages/72_🤖_Trading_Bot.py", "🤖 Trading Bot", "AI trading bot + Telegram control"),
        ("pages/78_📈_Pluang_Agent.py", "📈 Pluang Agent", "Multi-agent portfolio system (READ_ONLY)"),
        ("pages/85_🧠_SIER_Research.py", "🧠 SIER Research", "Foundation model forecasting (Kronos)"),
    ]),
    ("📰 Berita & Market", [
        ("pages/12_📰_News_Sentiment.py", "📰 News Sentiment", "Analisis sentimen berita via NLP VADER"),
        ("pages/13_🤖_Sentimeter.py", "🤖 Sentimeter", "AI sentiment + rekomendasi"),
        ("pages/14_📰_Auto_News.py", "📰 Auto News", "Pipeline berita (Docker + Milvus)"),
        ("pages/22_💰_Bursarium.py", "💰 Bursarium", "Edge API IDX (Cloudflare)"),
        ("pages/23_🏦_IDX_API.py", "🏦 IDX API", "Akses data resmi IDX"),
        ("pages/61_📊_IDX_Market_Summary.py", "📊 IDX Market Summary", "Ringkasan pasar harian"),
        ("pages/73_🏦_IDX_API_Explorer.py", "🏦 IDX API Explorer", "Akses data resmi IDX (interactive)"),
        ("pages/77_🏦_Bursarium_Explorer.py", "🏦 Bursarium Explorer", "Edge API IDX (interactive)"),
    ]),
    ("🧠 AI & MCP", [
        ("pages/15_🧠_StockAI.py", "🧠 StockAI", "Skor AI komprehensif"),
        ("pages/16_🤖_AI_Saham.py", "🤖 AI Saham", "Analisis AI + ML trading"),
        ("pages/17_🦅_Maverick_MCP.py", "🦅 Maverick MCP", "52 tools AI via MCP"),
        ("pages/18_🏦_Stock_MCP_Pro.py", "🏦 Stock MCP Pro", "MCP pro untuk analisis lanjutan"),
        ("pages/19_🚀_Pulse_CLI.py", "🚀 Pulse CLI", "AI agent CLI"),
        ("pages/91_🤖_Hermes_Agent.py", "🤖 Hermes Agent", "Multi-agent CLI (original UI)"),
        ("pages/96_🤖_Hermes_Agent_Niskava.py", "🎨 Hermes Agent (Niskava UI)", "Multi-agent CLI (modern UI)"),
    ]),
    ("📥 Data & Import", [
        ("pages/26_📊_Indo_Scraper.py", "📊 Indo Scraper", "Scraper data saham Indonesia"),
        ("pages/27_📥_Bulk_Download.py", "📥 Bulk Download", "Bulk download data"),
        ("pages/54_📑_IDXLens.py", "📑 IDXLens", "Ekstraksi laporan keuangan (XBRL/XLSX/PDF)"),
        ("pages/55_🔄_Update_Data_Massal.py", "🔄 Update Data Massal", "Update OHLCV 1 tahun untuk banyak saham"),
        ("pages/56_🚀_Potential_Gainers.py", "🚀 Potential Gainers", "Saham berpotensi naik"),
        ("pages/60_📊_idx_dataset.py", "📊 idx dataset", "Dataset IDX"),
        ("pages/68_📥_IDX_Bulk_Download.py", "📥 IDX Bulk Download", "Scraper data IDX via Cloudscraper"),
        ("pages/76_🏗️_Indonesian_ETL.py", "🏗️ Indonesian ETL", "Pipeline ETL PostgreSQL"),
        ("pages/99_📥_Import_Data.py", "📥 Import Data", "Upload Excel/PDF massal ke database"),
    ]),
    ("🎨 Showcase & Live Apps", [
        ("pages/20_⚡_Live_Price.py", "⚡ Live Price", "Harga saham real-time"),
        ("pages/28_🚀_BOZ_NextJS.py", "🚀 BOZ NextJS", "Intelligence dashboard (Next.js)"),
        ("pages/29_💎_IDX_UI.py", "💎 IDX UI", "Screener + fundamental UI"),
        ("pages/33_🖥️_Stocks_Dashboard.py", "🖥️ Stocks Dashboard", "Dashboard terminal"),
        ("pages/62_🔮_BursaLens.py", "🔮 BursaLens", "Prediksi LSTM + News"),
        ("pages/63_📅_Friday_Screener.py", "📅 Friday Screener", "Screening fundamental (CLI)"),
        ("pages/66_🤖_Sahamku_Bot.py", "🤖 Sahamku Bot", "Telegram bot scan saham"),
        ("pages/67_📊_Quantist_API.py", "📊 Quantist API", "Institutional backend API"),
        ("pages/71_📈_STACN_Prediction.py", "📈 STACN Prediction", "Prediksi harga sektoral (AI)"),
        ("pages/79_📈_IPO_Terminal.py", "📈 IPO Terminal", "Analisis IPO BEI 2026"),
        ("pages/80_🧘_IDX_CortisolMeter.py", "🧘 IDX Cortisol Meter", "Ukur tingkat volatilitas saham"),
        ("pages/81_📈_Stock_Market_Analyst.py", "📈 Stock Market Analyst", "Analisis teknikal + ML forecast"),
        ("pages/82_🛡️_ArgusIDX.py", "🛡️ ArgusIDX", "Fact-checker tips saham"),
        ("pages/83_🚀_Angkasaham.py", "🚀 Angkasaham", "ML Screener gratis 900+ emiten"),
        ("pages/88_🌾_Panen.py", "🌾 Panen", "Desktop decision engine"),
        ("pages/94_🏛️_IDX_BEI_Toolkit.py", "🏛️ IDX BEI Toolkit", "CLI 26 command idx-bei"),
        ("pages/95_🏛️_IDX_BEI_Dashboard.py", "🏛️ IDX BEI Dashboard", "Dashboard idx-bei (iframe)"),
    ]),
]

# Render section + clickable card
for section_name, items in sections_info:
    st.markdown(f'<div class="category-header">{section_name}</div>', unsafe_allow_html=True)
    for path, title, desc in items:
        full_path = os.path.join("/home/server/idx-super-app", path)
        if not os.path.exists(full_path):
            continue  # skip kalau file tidak ada
        with st.container(border=True):
            c1, c2 = st.columns([5, 1])
            with c1:
                st.markdown(f"**{title}**")
                st.caption(desc)
            with c2:
                st.page_link(path, label="Buka →", icon="↗")

st.markdown("""
<div class="footer">
    🏆 <b>IDX Super Terminal v4.0</b> — 79+ Open Source Projects<br>
    Streamlit • FastAPI • Next.js • Deno • Bun • Docker • PostgreSQL • MCP
</div>
""", unsafe_allow_html=True)
