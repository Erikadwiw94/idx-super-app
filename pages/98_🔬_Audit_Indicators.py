import streamlit as st
import os
import re
import glob
import pandas as pd
from collections import defaultdict

st.set_page_config(page_title="Audit Indicators", layout="wide")
st.title("🔬 Audit Indikator per Halaman")
st.markdown("""
Scan semua file di folder `pages/` untuk mendeteksi **indikator apa saja**
yang dipakai tiap halaman (RSI, MACD, PER, broker flow, dll).
""")

PAGES_DIR = "/home/server/idx-super-app/pages"

# ===== POLA INDIKATOR (case-insensitive regex) =====
INDICATOR_PATTERNS = {
    "📊 Teknikal": {
        "RSI": r"\bRSI\b",
        "MACD": r"\bMACD\b",
        "MA/SMA": r"\b(?:SMA|MA)\s*\d+\b|\bsma_?\d+\b|\bma_?\d+\b",
        "EMA": r"\bEMA\b",
        "Bollinger Bands": r"\bBollinger\b|\bbb_?\w+\b",
        "ADX": r"\bADX\b",
        "OBV": r"\bOBV\b",
        "ATR": r"\bATR\b",
        "Stochastic": r"\bStoch(?:astic)?\b",
        "Williams %R": r"\bWilliam",
        "CCI": r"\bCCI\b",
        "ROC": r"\bROC\b",
        "MFI": r"\bMFI\b",
        "VWAP": r"\bVWAP\b",
        "Donchian": r"\bDonchian\b",
        "Ichimoku": r"\bIchimoku\b",
        "Parabolic SAR": r"\bParabolic\b|\bSAR\b",
        "Support/Resistance": r"\bsupport\b|\bresistance\b|\bS/R\b",
        "Volume Ratio": r"\bvol(?:ume)?[_\s]*ratio\b|\bvolume\s*spike\b|\bVR\b",
    },
    "💰 Fundamental": {
        "PER/P-E": r"\bPER\b|\bP/E\b",
        "PBV/P-B": r"\bPBV\b|\bP/B\b",
        "ROE": r"\bROE\b",
        "ROA": r"\bROA\b",
        "DER/D-E": r"\bDER\b|\bD/E\b",
        "EPS": r"\bEPS\b",
        "Market Cap": r"\bmarket\s*cap\b|\bmarketcap\b|\bmktcap\b",
        "Dividend": r"\bdividend\b|\bdiv_?yield\b|\bpayout\b",
        "Revenue": r"\brevenue\b",
        "Profit/Net Income": r"\bprofit\b|\bnet\s*income\b",
        "Margin": r"\bmargin\b",
        "Current Ratio": r"\bcurrent\s*ratio\b",
        "Cash Flow": r"\bcash\s*flow\b|\bfree\s*cash\s*flow\b|\bFCF\b",
        "DCF": r"\bDCF\b",
        "Graham": r"\bGraham\b",
        "Fair Value": r"\bfair\s*value\b|\bintrinsic\b",
        "Altman Z": r"\bAltman\b|\bZ[-_ ]?score\b",
    },
    "🕵️ Bandarmology": {
        "Broker Summary": r"\bbroker[_\s]*summary\b",
        "Bandar/Bandarmology": r"\bbandar\b|\bbandarmology\b",
        "Accumulation/Distribution": r"\baccumulation\b|\bdistribution\b",
        "Foreign Flow": r"\bforeign[_\s]*flow\b|\bforeign[_\s]*buy\b|\bforeign[_\s]*sell\b",
        "Net Buy/Sell": r"\bnet[_\s]*buy\b|\bnet[_\s]*sell\b|\bnet[_\s]*flow\b",
        "Bid/Offer": r"\bbid\b|\boffer\b|\bspread\b",
        "Whale": r"\bwhale\b",
        "UPS Score": r"\bUPS\b",
        "Bandar Score": r"\bbandar[_\s]*score\b",
    },
    "📰 Sentiment": {
        "News": r"\bnews\b",
        "Sentiment": r"\bsentiment\b",
        "NLP/VADER": r"\bVADER\b|\bNLP\b",
        "LLM/AI Reasoning": r"\bLLM\b|\bAI[_\s]*reasoning\b",
    },
    "⚠️ Volatility/Risk": {
        "Volatility": r"\bvolatil",
        "Drawdown": r"\bdrawdown\b",
        "Sharpe": r"\bsharpe\b",
        "Sortino": r"\bsortino\b",
        "Beta": r"\bbeta\b",
        "Cortisol Score": r"\bcortisol\b",
        "ARB/ARA": r"\bARB\b|\bARA\b",
    },
    "📈 Backtest/Signal": {
        "Backtest": r"\bbacktest\b",
        "Signal": r"\bsignal\b",
        "Golden/Death Cross": r"\bgolden[_\s]*cross\b|\bdeath[_\s]*cross\b",
        "Strategy": r"\bstrategy\b",
        "Win Rate": r"\bwin[_\s]*rate\b",
    },
    "🎯 Pattern/Structure": {
        "Pattern": r"\bpattern\b",
        "Breakout": r"\bbreakout\b",
        "Breakdown": r"\bbreakdown\b",
        "Pullback": r"\bpullback\b",
        "Wyckoff/Minervini": r"\bWyckoff\b|\bMinervini\b",
        "Fibonacci": r"\bfibonacci\b",
    },
    "🌐 Market Context": {
        "IHSG/Composite": r"\bIHSG\b|\bCOMPOSITE\b",
        "Indices (LQ45/IDX30/IDX80)": r"\bLQ45\b|\bIDX30\b|\bIDX80\b|\bKOMPAS100\b|\bJII70\b",
        "Sector": r"\bsector\b|\bsectoral\b",
        "Market Regime": r"\bregime\b|\bmarket[_\s]*context\b",
    },
}

# ===== SCAN =====
@st.cache_data(ttl=300)
def scan_all():
    rows = []
    for file_path in sorted(glob.glob(f"{PAGES_DIR}/*.py")):
        name = os.path.basename(file_path)
        if name.startswith("_"):
            continue
        try:
            text = open(file_path, "r", encoding="utf-8", errors="ignore").read()
        except Exception:
            continue

        # Kumpulkan indikator per halaman
        for cat, ind_dict in INDICATOR_PATTERNS.items():
            for ind_name, pattern in ind_dict.items():
                matches = re.findall(pattern, text, flags=re.IGNORECASE)
                if matches:
                    rows.append({
                        "page": name,
                        "category": cat,
                        "indicator": ind_name,
                        "count": len(matches),
                    })
    return pd.DataFrame(rows)


with st.spinner("Memindai 73 halaman..."):
    df = scan_all()

if df.empty:
    st.warning("Tidak ada indikator yang terdeteksi.")
    st.stop()

# ===== RINGKASAN =====
st.markdown("---")
st.subheader("📊 Ringkasan")

total_pages = df["page"].nunique()
total_indicators = df["indicator"].nunique()
total_detections = len(df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("📄 Halaman pakai indikator", total_pages)
c2.metric("🔢 Indikator unik", total_indicators)
c3.metric("🔍 Total deteksi", total_detections)
c4.metric("📊 Kategori", df["category"].nunique())

# ===== FILTER =====
st.markdown("---")
st.subheader("🔎 Filter")

col1, col2, col3 = st.columns(3)
with col1:
    search = st.text_input("🔍 Cari halaman/indikator:", placeholder="misal: RSI, broker, BBCA")
with col2:
    cat_filter = st.multiselect("Kategori:", sorted(df["category"].unique().tolist()), default=[])
with col3:
    min_count = st.number_input("Min. kemunculan:", min_value=1, max_value=50, value=1)

dff = df.copy()
if search:
    q = search.lower()
    dff = dff[dff["page"].str.lower().str.contains(q) | dff["indicator"].str.lower().str.contains(q)]
if cat_filter:
    dff = dff[dff["category"].isin(cat_filter)]
dff = dff[dff["count"] >= min_count]

# ===== TABEL DETAIL =====
st.markdown("---")
st.subheader(f"📋 Detail Indikator ({len(dff)} baris)")

st.dataframe(
    dff.sort_values(["category", "indicator", "page"]),
    use_container_width=True,
    width="stretch",
    height=500,
)

# ===== MATRIKS HALAMAN × INDIKATOR =====
st.markdown("---")
st.subheader("🔢 Matriks: Halaman × Indikator")

pivot = dff.pivot_table(
    index="page", columns="indicator", values="count", aggfunc="sum", fill_value=0
)
# Tampilkan hanya indikator yang ada (kolom tidak semua 0)
pivot = pivot.loc[:, (pivot != 0).any(axis=0)]

if not pivot.empty:
    st.dataframe(
        pivot.style.background_gradient(cmap="Greens", axis=None),
        use_container_width=True,
        width="stretch",
        height=600,
    )
    st.caption(f"{pivot.shape[0]} halaman × {pivot.shape[1]} indikator")
else:
    st.info("Tidak ada data untuk ditampilkan di matriks.")

# ===== RINGKASAN PER HALAMAN =====
st.markdown("---")
st.subheader("📄 Ringkasan per Halaman")

summary = []
for page, grp in dff.groupby("page"):
    inds = grp.sort_values("count", ascending=False)["indicator"].tolist()
    cats = grp["category"].unique().tolist()
    summary.append({
        "page": page,
        "n_indicators": len(inds),
        "categories": ", ".join(cats),
        "indicators": ", ".join(inds),
    })

df_sum = pd.DataFrame(summary).sort_values("n_indicators", ascending=False)

st.dataframe(
    df_sum,
    use_container_width=True,
    width="stretch",
    height=400,
)

# ===== CHART =====
st.markdown("---")
c_l, c_r = st.columns(2)

with c_l:
    st.subheader("📊 Indikator Paling Sering Dipakai")
    top_ind = dff.groupby("indicator").size().sort_values(ascending=False).head(20)
    st.bar_chart(top_ind)

with c_r:
    st.subheader("📊 Halaman dengan Indikator Terbanyak")
    top_page = dff.groupby("page")["indicator"].nunique().sort_values(ascending=False).head(20)
    st.bar_chart(top_page)

# ===== EXPORT =====
st.markdown("---")
st.subheader("💾 Export")
csv = df.to_csv(index=False).encode("utf-8")
st.download_button(
    "📥 Download CSV (Semua Indikator)",
    data=csv,
    file_name="indicators_audit.csv",
    mime="text/csv",
)

st.caption("💡 Cache 5 menit. Refresh setelah edit halaman.")
