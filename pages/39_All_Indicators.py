import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta_classic as ta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from curl_cffi import requests as curl_requests

st.set_page_config(page_title="All Indicators", page_icon="📈", layout="wide")
st.title("📈 All Indicators (Setara Stockbit Pro)")
st.write("Jelajahi 40+ indikator teknikal populer untuk analisis saham IDX.")
st.divider()

# ============================================================
# DEFINISI INDIKATOR & CARA HITUNGNYA
# Format: "Nama Indikator": (fungsi_ta, {parameter}, overlay_di_harga_bool)
# ============================================================
INDICATOR_MAP = {
    # --- MOMENTUM ---
    "RSI": ("rsi", {"length": 14}, False),
    "MACD": ("macd", {}, False),
    "Stochastic": ("stoch", {}, False),
    "Stochastic RSI": ("stochrsi", {}, False),
    "Williams %R": ("willr", {"length": 14}, False),
    "CCI": ("cci", {"length": 20}, False),
    "TRIX": ("trix", {"length": 30}, False),
    "Ultimate Oscillator": ("uo", {}, False),
    "Rate of Change": ("roc", {"length": 12}, False),
    "Awesome Oscillator": ("ao", {}, False),
    "Fisher Transform": ("fisher", {"length": 9}, False),
    "Klinger Oscillator": ("kvo", {}, False),
    "Know Sure Thing": ("kst", {}, False),
    "True Strength Index": ("tsi", {}, False),
    "Relative Vigor Index": ("rvi", {"length": 10}, False),
    "Momentum": ("mom", {"length": 10}, False),
    "Mass Index": ("massi", {}, False),
    "SMI Ergodic": ("smi", {}, False),
    "Price Oscillator": ("ppo", {}, False),

    # --- MOVING AVERAGE (OVERLAY DI HARGA) ---
    "SMA": ("sma", {"length": 20}, True),
    "EMA": ("ema", {"length": 20}, True),
    "WMA": ("wma", {"length": 20}, True),
    "HMA": ("hma", {"length": 20}, True),
    "VWMA": ("vwma", {"length": 20}, True),
    "DEMA": ("dema", {"length": 20}, True),
    "TEMA": ("tema", {"length": 20}, True),
    "KAMA": ("kama", {"length": 10}, True),
    "TRIMA": ("trima", {"length": 20}, True),
    "Midpoint": ("midpoint", {"length": 20}, True),
    "Linear Regression": ("linreg", {"length": 14}, True),
    "McGinley Dynamic": ("mcgd", {"length": 14}, True),
    "Least Squares MA": ("linreg", {"length": 25}, True),

    # --- TREND STRENGTH ---
    "ADX": ("adx", {"length": 14}, False),
    "Aroon": ("aroon", {"length": 14}, False),
    "Vortex": ("vortex", {"length": 14}, False),
    "Supertrend": ("supertrend", {}, True),
    "Parabolic SAR": ("psar", {}, True),
    "Trend Strength Index": ("tsi", {}, False),

    # --- VOLATILITY ---
    "Bollinger Bands": ("bbands", {"length": 20}, True),
    "ATR": ("atr", {"length": 14}, False),
    "Keltner Channels": ("kc", {"length": 20}, True),
    "Donchian Channels": ("donchian", {"length": 20}, True),
    "Standard Deviation": ("stdev", {"length": 20}, False),
    "True Range": ("true_range", {}, False),
    "Historical Volatility": ("hv", {"length": 20}, False),
    "Price Channel": ("donchian", {"length": 20}, True),

    # --- VOLUME ---
    "OBV": ("obv", {}, False),
    "VWAP": ("vwap", {}, True),
    "MFI": ("mfi", {"length": 14}, False),
    "Accumulation/Distribution": ("ad", {}, False),
    "Chaikin Money Flow": ("cmf", {"length": 20}, False),
    "Ease of Movement": ("eom", {"length": 14}, False),
    "Price Volume Trend": ("pvt", {}, False),
    "Volume Oscillator": ("pvo", {}, False),
    "Net Volume": ("obv", {}, False),

    # --- OTHER / SPECIAL ---
    "Ichimoku Cloud": ("ichimoku", {}, True),
    "Pivot Points": ("pivot", {}, True),
    "Zig Zag": ("zigzag", {"legs": 10}, True),
    "Williams Alligator": ("alligator", {}, True),
    "Williams Fractal": ("fractal", {}, True),
    "Median Price": ("midprice", {"length": 1}, True),
    "Typical Price": ("midprice", {"length": 1}, True),
    "Envelope": ("sma", {"length": 20}, True),
}

CATEGORIES = {
    "Momentum": [k for k in INDICATOR_MAP if k in ["RSI", "MACD", "Stochastic", "Stochastic RSI", "Williams %R", "CCI", "TRIX", "Ultimate Oscillator", "Rate of Change", "Awesome Oscillator", "Fisher Transform", "Klinger Oscillator", "Know Sure Thing", "True Strength Index", "Relative Vigor Index", "Momentum", "Mass Index", "SMI Ergodic", "Price Oscillator"]],
    "Moving Average": [k for k in INDICATOR_MAP if k in ["SMA", "EMA", "WMA", "HMA", "VWMA", "DEMA", "TEMA", "KAMA", "TRIMA", "Midpoint", "Linear Regression", "McGinley Dynamic", "Least Squares MA"]],
    "Trend Strength": [k for k in INDICATOR_MAP if k in ["ADX", "Aroon", "Vortex", "Supertrend", "Parabolic SAR", "Trend Strength Index"]],
    "Volatility": [k for k in INDICATOR_MAP if k in ["Bollinger Bands", "ATR", "Keltner Channels", "Donchian Channels", "Standard Deviation", "True Range", "Historical Volatility", "Price Channel"]],
    "Volume": [k for k in INDICATOR_MAP if k in ["OBV", "VWAP", "MFI", "Accumulation/Distribution", "Chaikin Money Flow", "Ease of Movement", "Price Volume Trend", "Volume Oscillator", "Net Volume"]],
    "Other / Special": [k for k in INDICATOR_MAP if k in ["Ichimoku Cloud", "Pivot Points", "Zig Zag", "Williams Alligator", "Williams Fractal", "Median Price", "Typical Price", "Envelope"]],
}

# --- PANEL PARAMETER ---
col1, col2, col3 = st.columns([1, 2, 2])
with col1:
    ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()
with col2:
    category = st.selectbox("Kategori:", list(CATEGORIES.keys()))
with col3:
    indicator = st.selectbox("Pilih Indikator:", CATEGORIES[category])

# --- FETCH DATA ---
@st.cache_data(ttl=300)
def get_data(t):
    try:
        session = curl_requests.Session(impersonate="chrome")
        ticker_obj = yf.Ticker(f"{t}.JK", session=session)
        df = ticker_obj.history(period="1y", interval="1d", timeout=20)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df
    except:
        return pd.DataFrame()

with st.spinner(f"Mengambil data {ticker}..."):
    df = get_data(ticker)

if df.empty:
    st.error("Data tidak ditemukan. Coba lagi nanti atau ganti kode saham.")
    st.stop()

df = df.dropna(subset=['Close'])
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)

# Ambil definisi indikator
if indicator not in INDICATOR_MAP:
    st.error(f"Indikator {indicator} belum dikonfigurasi.")
    st.stop()

func_name, params, is_overlay = INDICATOR_MAP[indicator]

# Siapkan Figure
if is_overlay:
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'].dropna(), name="Harga"))
    current_row = 1
else:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.5, 0.5], vertical_spacing=0.05)
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'].dropna(), name="Harga"), row=1, col=1)
    current_row = 2

# --- HITUNG INDIKATOR ---
try:
    before_cols = set(df.columns)
    
    # Panggil fungsi ta dinamis
    ta_func = getattr(df.ta, func_name, None)
    if ta_func is None:
        st.error(f"Fungsi '{func_name}' tidak tersedia di pandas_ta_classic.")
        st.stop()
        
    result = ta_func(**params, append=True)
    
    new_cols = [c for c in df.columns if c not in before_cols]
    
    if not new_cols:
        st.warning(f"Tidak ada kolom baru yang dihasilkan oleh {indicator}. Mungkin indikator ini memerlukan input khusus (seperti Zig Zag/Fractal).")
    else:
        # Plot setiap kolom baru
        for col in new_cols:
            # Bersihkan nama untuk legend
            legend_name = col.replace(f"_{params.get('length', '')}", "").replace("_", " ").title()
            
            # Deteksi jika ini histogram/bar (kolom dengan Huruf Besar & berisi negatif)
            is_hist = 'Hist' in col or 'MACDh' in col or 'Histogram' in col
            
            if is_hist:
                fig.add_trace(go.Bar(x=df.index, y=df[col], name=legend_name, marker_color='gray'), row=current_row, col=1)
            else:
                fig.add_trace(go.Scatter(x=df.index, y=df[col], name=legend_name), row=current_row, col=1)
        
        # Tambahkan level referensi untuk indikator tertentu
        if indicator == "RSI":
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=current_row, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=current_row, col=1)
        elif indicator == "Stochastic":
            fig.add_hline(y=80, line_dash="dash", line_color="red", row=current_row, col=1)
            fig.add_hline(y=20, line_dash="dash", line_color="green", row=current_row, col=1)
        elif indicator == "Williams %R":
            fig.add_hline(y=-20, line_dash="dash", line_color="red", row=current_row, col=1)
            fig.add_hline(y=-80, line_dash="dash", line_color="green", row=current_row, col=1)
        elif indicator == "MFI":
            fig.add_hline(y=80, line_dash="dash", line_color="red", row=current_row, col=1)
            fig.add_hline(y=20, line_dash="dash", line_color="green", row=current_row, col=1)
            
except Exception as e:
    st.error(f"Gagal menghitung {indicator}: {e}")
    if not is_overlay:
        fig.add_trace(go.Scatter(x=[], y=[], name="Error"), row=2, col=1)

# --- TAMPILKAN GRAFIK ---
fig.update_layout(
    height=700, 
    xaxis_rangeslider_visible=False, 
    margin=dict(l=20, r=20, t=40, b=20),
    title=f"{indicator} - {ticker}",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
)
st.plotly_chart(fig, use_container_width=True)

# --- INFO INDIKATOR ---
with st.expander("ℹ️ Tentang Indikator Ini"):
    st.write(f"**Nama:** {indicator}")
    st.write(f"**Fungsi pandas_ta:** `ta.{func_name}(**{params})`")
    st.write(f"**Tipe:** {'Overlay di Harga (Trend/MA)' if is_overlay else 'Panel Terpisah (Momentum/Volume/Volatility)'}")
    
with st.expander("📋 Lihat Data Mentah (5 Baris Terakhir)"):
    st.dataframe(df.tail(), use_container_width=True)
