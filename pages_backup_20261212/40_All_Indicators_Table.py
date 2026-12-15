import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import pandas_ta_classic as ta
from curl_cffi import requests as curl_requests

st.set_page_config(page_title="All Indicators Table", page_icon="📊", layout="wide")

# --- CUSTOM CSS UNTUK TAMPILAN PREMIUM ---
st.markdown("""
<style>
    /* Gradient Header */
    .header-container {
        background: linear-gradient(135deg, #1e3a8a 0%, #0f172a 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    }
    .header-container h1 {
        margin: 0;
        font-size: 2.2rem;
    }
    
    /* Metric Cards */
    .metric-card {
        background: linear-gradient(135deg, #2d3748 0%, #1a202c 100%);
        padding: 1.2rem;
        border-radius: 12px;
        border-left: 4px solid #4299e1;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        margin-bottom: 0.5rem;
    }
    .metric-card .label {
        color: #a0aec0;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    .metric-card .value {
        color: #ffffff;
        font-size: 1.6rem;
        font-weight: bold;
        margin-top: 0.3rem;
    }
    .metric-card .value-bullish { color: #48bb78; }
    .metric-card .value-bearish { color: #f56565; }
    .metric-card .value-neutral { color: #ecc94b; }
    
    /* Signal Badge */
    .badge {
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: bold;
        display: inline-block;
    }
    .badge-bullish { background: rgba(72, 187, 120, 0.2); color: #48bb78; border: 1px solid #48bb78; }
    .badge-bearish { background: rgba(245, 101, 101, 0.2); color: #f56565; border: 1px solid #f56565; }
    .badge-neutral { background: rgba(236, 201, 75, 0.2); color: #ecc94b; border: 1px solid #ecc94b; }
    
    /* Group Card */
    .group-card {
        background: #1a202c;
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 1rem;
        border: 1px solid #2d3748;
    }
    
    /* Tab Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #2d3748;
        border-radius: 8px;
        padding: 8px 16px;
    }
</style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.markdown("""
<div class="header-container">
    <h1>📊 Indicator Dashboard</h1>
    <p style="margin: 5px 0 0 0; color: #cbd5e0;">Real-time technical analysis for IDX stocks</p>
</div>
""", unsafe_allow_html=True)

# --- PANEL PARAMETER ---
col1, col2, col3 = st.columns([1, 1, 1])
with col1:
    ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()
with col2:
    period = st.selectbox("Periode Data:", ["3mo", "6mo", "1y", "2y"], index=2)
with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🔍 Analyze All Indicators", type="primary", use_container_width=True)

st.divider()

@st.cache_data(ttl=300)
def get_data(t, p):
    try:
        session = curl_requests.Session(impersonate="chrome")
        ticker_obj = yf.Ticker(f"{t}.JK", session=session)
        df = ticker_obj.history(period=p, interval="1d", timeout=20)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna(subset=['Close'])
    except:
        return pd.DataFrame()

# ============================================================
# DAFTAR INDIKATOR DENGAN FUNGSI SINYAL OTOMATIS
# Format: (Kategori, Nama, Fungsi TA, Parameter, Tipe_Sinyal)
# Tipe Sinyal: "rsi", "macd", "trend", "bb", "stoch", "none"
# ============================================================
ALL_INDICATORS = [
    # MOMENTUM
    ("Momentum", "RSI (14)", "rsi", {"length": 14}, "rsi"),
    ("Momentum", "RSI (7)", "rsi", {"length": 7}, "rsi"),
    ("Momentum", "MACD", "macd", {}, "macd"),
    ("Momentum", "Stochastic", "stoch", {}, "stoch"),
    ("Momentum", "Stochastic RSI", "stochrsi", {}, "stoch"),
    ("Momentum", "Williams %R", "willr", {"length": 14}, "willr"),
    ("Momentum", "CCI (20)", "cci", {"length": 20}, "none"),
    ("Momentum", "TRIX (30)", "trix", {"length": 30}, "none"),
    ("Momentum", "Ultimate Oscillator", "uo", {}, "uo"),
    ("Momentum", "Rate of Change", "roc", {"length": 12}, "roc"),
    ("Momentum", "Awesome Oscillator", "ao", {}, "ao"),
    ("Momentum", "Fisher Transform", "fisher", {"length": 9}, "none"),
    ("Momentum", "Momentum (10)", "mom", {"length": 10}, "none"),
    ("Momentum", "Mass Index", "massi", {}, "none"),
    ("Momentum", "SMI Ergodic", "smi", {}, "none"),
    ("Momentum", "Klinger", "kvo", {}, "none"),

    # MOVING AVERAGE
    ("Moving Average", "SMA 10", "sma", {"length": 10}, "trend"),
    ("Moving Average", "SMA 20", "sma", {"length": 20}, "trend"),
    ("Moving Average", "SMA 50", "sma", {"length": 50}, "trend"),
    ("Moving Average", "SMA 200", "sma", {"length": 200}, "trend"),
    ("Moving Average", "EMA 10", "ema", {"length": 10}, "trend"),
    ("Moving Average", "EMA 20", "ema", {"length": 20}, "trend"),
    ("Moving Average", "EMA 50", "ema", {"length": 50}, "trend"),
    ("Moving Average", "WMA 20", "wma", {"length": 20}, "trend"),
    ("Moving Average", "HMA 20", "hma", {"length": 20}, "trend"),
    ("Moving Average", "VWMA 20", "vwma", {"length": 20}, "trend"),
    ("Moving Average", "DEMA 20", "dema", {"length": 20}, "trend"),
    ("Moving Average", "TEMA 20", "tema", {"length": 20}, "trend"),
    ("Moving Average", "KAMA 10", "kama", {"length": 10}, "trend"),
    ("Moving Average", "TRIMA 20", "trima", {"length": 20}, "trend"),
    ("Moving Average", "McGinley", "mcgd", {"length": 14}, "trend"),

    # TREND STRENGTH
    ("Trend Strength", "ADX (14)", "adx", {"length": 14}, "none"),
    ("Trend Strength", "Aroon Up", "aroon", {"length": 14}, "none"),
    ("Trend Strength", "Vortex +", "vortex", {"length": 14}, "none"),
    ("Trend Strength", "Supertrend", "supertrend", {}, "supertrend"),
    ("Trend Strength", "Parabolic SAR", "psar", {}, "psar"),
    ("Trend Strength", "True Strength Index", "tsi", {}, "none"),

    # VOLATILITY
    ("Volatility", "Bollinger Upper", "bbands", {"length": 20}, "bb"),
    ("Volatility", "Bollinger Middle", "bbands", {"length": 20}, "bb"),
    ("Volatility", "Bollinger Lower", "bbands", {"length": 20}, "bb"),
    ("Volatility", "ATR (14)", "atr", {"length": 14}, "none"),
    ("Volatility", "Keltner Upper", "kc", {"length": 20}, "none"),
    ("Volatility", "Donchian Upper", "donchian", {"length": 20}, "none"),
    ("Volatility", "Std Deviation", "stdev", {"length": 20}, "none"),
    ("Volatility", "Historical Vol", "hv", {"length": 20}, "none"),

    # VOLUME
    ("Volume", "OBV", "obv", {}, "none"),
    ("Volume", "VWAP", "vwap", {}, "trend"),
    ("Volume", "MFI (14)", "mfi", {"length": 14}, "mfi"),
    ("Volume", "Accum/Dist", "ad", {}, "none"),
    ("Volume", "Chaikin MF", "cmf", {"length": 20}, "none"),
    ("Volume", "Ease of Movement", "eom", {"length": 14}, "none"),
    ("Volume", "Price Volume Trend", "pvt", {}, "none"),
    ("Volume", "Volume Oscillator", "pvo", {}, "none"),
]

def get_signal(signal_type, value, latest_price, extra_data=None):
    """Menentukan sinyal berdasarkan tipe indikator."""
    try:
        if pd.isna(value):
            return "neutral", "N/A"
        
        if signal_type == "rsi":
            if value >= 70: return "bearish", "Overbought"
            elif value <= 30: return "bullish", "Oversold"
            else: return "neutral", "Netral"
        
        elif signal_type == "stoch" or signal_type == "willr":
            if value >= 80: return "bearish", "Overbought"
            elif value <= 20: return "bullish", "Oversold"
            else: return "neutral", "Netral"
        
        elif signal_type == "mfi":
            if value >= 80: return "bearish", "Overbought"
            elif value <= 20: return "bullish", "Oversold"
            else: return "neutral", "Netral"
        
        elif signal_type == "macd":
            if extra_data is not None:
                macd, signal = extra_data
                if macd > signal: return "bullish", "Bullish Cross"
                else: return "bearish", "Bearish Cross"
            return "neutral", "Netral"
        
        elif signal_type == "trend":
            if latest_price > value: return "bullish", "Above"
            else: return "bearish", "Below"
        
        elif signal_type == "supertrend":
            return "neutral", "Active"
        
        elif signal_type == "psar":
            if latest_price > value: return "bullish", "Below Price"
            else: return "bearish", "Above Price"
        
        elif signal_type == "bb":
            return "neutral", "Band"
        
        elif signal_type == "roc" or signal_type == "ao":
            if value > 0: return "bullish", "Positive"
            else: return "bearish", "Negative"
        
        elif signal_type == "uo":
            if value > 70: return "bearish", "Overbought"
            elif value < 30: return "bullish", "Oversold"
            else: return "neutral", "Netral"
        
        return "neutral", "Netral"
    except:
        return "neutral", "N/A"


def calculate_all_indicators(df):
    results = []
    latest_price = df['Close'].iloc[-1]
    
    for category, name, func_name, params, sig_type in ALL_INDICATORS:
        try:
            df_temp = df.copy()
            ta_func = getattr(df_temp.ta, func_name, None)
            if ta_func is None:
                results.append({"Kategori": category, "Indikator": name, "Nilai": "N/A", "Sinyal": "neutral", "Status": "N/A"})
                continue
            
            before_cols = set(df_temp.columns)
            ta_func(**params, append=True)
            new_cols = [c for c in df_temp.columns if c not in before_cols]
            
            if not new_cols:
                results.append({"Kategori": category, "Indikator": name, "Nilai": "N/A", "Sinyal": "neutral", "Status": "N/A"})
                continue
            
            # Pilih kolom yang paling relevan
            chosen_col = new_cols[0]
            extra_data = None
            
            if "MACD" in name:
                macd_cols = [c for c in new_cols if "MACD_" in c and "MACDs" not in c and "MACDh" not in c]
                signal_cols = [c for c in new_cols if "MACDs" in c]
                if macd_cols and signal_cols:
                    chosen_col = macd_cols[0]
                    extra_data = (df_temp[macd_cols[0]].iloc[-1], df_temp[signal_cols[0]].iloc[-1])
            elif "Upper" in name and any("BBU" in c for c in new_cols):
                chosen_col = [c for c in new_cols if "BBU" in c][0]
            elif "Middle" in name and any("BBM" in c for c in new_cols):
                chosen_col = [c for c in new_cols if "BBM" in c][0]
            elif "Lower" in name and any("BBL" in c for c in new_cols):
                chosen_col = [c for c in new_cols if "BBL" in c][0]
            elif "Keltner Upper" in name and any("KCU" in c for c in new_cols):
                chosen_col = [c for c in new_cols if "KCU" in c][0]
            elif "Donchian Upper" in name and any("DCU" in c for c in new_cols):
                chosen_col = [c for c in new_cols if "DCU" in c][0]
            elif "Aroon Up" in name and any("AROONU" in c for c in new_cols):
                chosen_col = [c for c in new_cols if "AROONU" in c][0]
            elif "Vortex +" in name and any("VTXP" in c for c in new_cols):
                chosen_col = [c for c in new_cols if "VTXP" in c][0]
            
            val = df_temp[chosen_col].iloc[-1]
            signal, status = get_signal(sig_type, val, latest_price, extra_data)
            
            # Format nilai
            if pd.isna(val):
                formatted_val = "N/A"
            elif isinstance(val, (int, float)):
                if abs(val) > 1000:
                    formatted_val = f"{val:,.2f}"
                else:
                    formatted_val = f"{val:.2f}"
            else:
                formatted_val = str(val)
            
            results.append({
                "Kategori": category, 
                "Indikator": name, 
                "Nilai": formatted_val, 
                "Sinyal": signal, 
                "Status": status
            })
            
        except Exception as e:
            results.append({"Kategori": category, "Indikator": name, "Nilai": "Error", "Sinyal": "neutral", "Status": str(e)[:20]})
    
    return results


if tombol:
    with st.spinner(f"Menghitung {len(ALL_INDICATORS)} indikator untuk {ticker}..."):
        df = get_data(ticker, period)
        
        if df.empty:
            st.error("Data tidak ditemukan. Coba lagi nanti.")
            st.stop()
        
        latest_price = df['Close'].iloc[-1]
        prev_price = df['Close'].iloc[-2]
        change_pct = (latest_price - prev_price) / prev_price * 100
        latest_date = df.index[-1].strftime('%d %b %Y')
        
        results = calculate_all_indicators(df)
        df_results = pd.DataFrame(results)
        
        # Hitung statistik sinyal
        bullish_count = len(df_results[df_results['Sinyal'] == 'bullish'])
        bearish_count = len(df_results[df_results['Sinyal'] == 'bearish'])
        neutral_count = len(df_results[df_results['Sinyal'] == 'neutral'])
        
        # Overall verdict
        if bullish_count > bearish_count * 1.5:
            overall = "STRONG BULLISH"
            overall_color = "bullish"
            overall_emoji = "🚀"
        elif bullish_count > bearish_count:
            overall = "BULLISH"
            overall_color = "bullish"
            overall_emoji = "🟢"
        elif bearish_count > bullish_count * 1.5:
            overall = "STRONG BEARISH"
            overall_color = "bearish"
            overall_emoji = "🔻"
        elif bearish_count > bullish_count:
            overall = "BEARISH"
            overall_color = "bearish"
            overall_emoji = "🔴"
        else:
            overall = "NEUTRAL"
            overall_color = "neutral"
            overall_emoji = "⚪"
        
        # --- HEADER METRICS (4 Kartu) ---
        c1, c2, c3, c4 = st.columns(4)
        
        with c1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">Harga Terakhir</div>
                <div class="value">Rp {latest_price:,.0f}</div>
                <div style="font-size: 0.85rem; color: {'#48bb78' if change_pct >= 0 else '#f56565'};">
                    {'▲' if change_pct >= 0 else '▼'} {abs(change_pct):.2f}% | {latest_date}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        with c2:
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: #48bb78;">
                <div class="label">Bullish Signals</div>
                <div class="value value-bullish">🟢 {bullish_count}</div>
                <div style="font-size: 0.85rem; color: #a0aec0;">dari {len(df_results)} indikator</div>
            </div>
            """, unsafe_allow_html=True)
        
        with c3:
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: #f56565;">
                <div class="label">Bearish Signals</div>
                <div class="value value-bearish">🔴 {bearish_count}</div>
                <div style="font-size: 0.85rem; color: #a0aec0;">dari {len(df_results)} indikator</div>
            </div>
            """, unsafe_allow_html=True)
        
        with c4:
            border_color = "#4299e1" if overall_color == "neutral" else ("#48bb78" if overall_color == "bullish" else "#f56565")
            st.markdown(f"""
            <div class="metric-card" style="border-left-color: {border_color};">
                <div class="label">Overall Verdict</div>
                <div class="value value-{overall_color}">{overall_emoji} {overall}</div>
                <div style="font-size: 0.85rem; color: #a0aec0;">{neutral_count} Netral</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.divider()
        
        # --- TABS PER KATEGORI ---
        categories = sorted(df_results["Kategori"].unique().tolist())
        tabs = st.tabs([f"📈 {cat}" for cat in categories] + ["🎯 Semua"])
        
        def render_table(df_cat, cat_name=None):
            if cat_name:
                title_html = f"<h3 style='color: #4299e1;'>📌 {cat_name}</h3>"
                st.markdown(title_html, unsafe_allow_html=True)
            
            # Render setiap indikator sebagai card mini
            for _, row in df_cat.iterrows():
                signal = row['Sinyal']
                if signal == 'bullish':
                    badge_class = "badge-bullish"
                    badge_text = "🟢 BULLISH"
                elif signal == 'bearish':
                    badge_class = "badge-bearish"
                    badge_text = "🔴 BEARISH"
                else:
                    badge_class = "badge-neutral"
                    badge_text = "⚪ NETRAL"
                
                st.markdown(f"""
                <div style="background: #1a202c; border-radius: 8px; padding: 12px 16px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; border: 1px solid #2d3748;">
                    <div style="flex: 2;">
                        <div style="color: #e2e8f0; font-weight: 600; font-size: 1rem;">{row['Indikator']}</div>
                        <div style="color: #718096; font-size: 0.8rem;">{row['Status']}</div>
                    </div>
                    <div style="flex: 1; text-align: right; color: #ffffff; font-size: 1.2rem; font-weight: bold;">{row['Nilai']}</div>
                    <div style="flex: 1; text-align: right;">
                        <span class="badge {badge_class}">{badge_text}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        for i, cat in enumerate(categories):
            with tabs[i]:
                df_cat = df_results[df_results["Kategori"] == cat]
                render_table(df_cat, cat)
        
        with tabs[len(categories)]:
            st.markdown("### 🎯 Ringkasan Semua Indikator")
            st.dataframe(df_results[["Kategori", "Indikator", "Nilai", "Sinyal", "Status"]], use_container_width=True, hide_index=True)
            
            csv = df_results.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Semua Indikator (CSV)",
                data=csv,
                file_name=f"indicators_{ticker}_{latest_date.replace(' ', '_')}.csv",
                mime="text/csv",
            )
