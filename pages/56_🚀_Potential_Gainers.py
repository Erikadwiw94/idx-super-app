import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import pandas_ta_classic as ta
from curl_cffi import requests as curl_requests
import os
import time
import json

st.set_page_config(page_title="Potential Gainers", page_icon="🚀", layout="wide")
st.title("🚀 Potential Top Gainers Scanner (All 963 IDX)")
st.write("Memindai seluruh saham IDX dengan sistem *Auto-Save* & *Resume*.")
st.warning("⚠️ **Disclaimer:** Alat bantu analisis. Selalu gunakan Stop Loss. Bukan ajakan membeli.")

EXCEL_PATH = "/home/server/idx-fundamental-analysis/Fundamental_IDX_Full.xlsx"
PROGRESS_FILE = "/home/server/idx-super-app/scan_results.json"

@st.cache_data(ttl=3600)
def get_all_tickers():
    if os.path.exists(EXCEL_PATH):
        try:
            df = pd.read_excel(EXCEL_PATH)
            tickers = df['Ticker'].dropna().astype(str).unique().tolist()
            return sorted(tickers)
        except Exception as e:
            st.error(f"Gagal membaca Excel: {e}")
            return []
    return []

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_progress(data):
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(data, f)

def scan_stock(ticker):
    try:
        session = curl_requests.Session(impersonate="chrome")
        df = yf.download(f"{ticker}.JK", period="1mo", interval="1d", progress=False, threads=False, session=session)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        if df.empty or len(df) < 20:
            return None
        df = df.dropna(subset=['Close'])
        if df.empty or df['Close'].iloc[-1] < 50:
            return None

        df.ta.sma(length=20, append=True)
        df.ta.rsi(length=14, append=True)
        df.ta.macd(append=True)

        latest = df.iloc[-1]
        prev = df.iloc[-2]
        close = latest['Close']
        prev_close = prev['Close']
        vol = latest['Volume']
        avg_vol = df['Volume'].tail(20).mean()
        sma20 = latest.get('SMA_20', close)
        rsi = latest.get('RSI_14', 50)
        macd_cols = [c for c in df.columns if 'MACD_' in c and 'MACDs' not in c and 'MACDh' not in c]
        sig_cols = [c for c in df.columns if 'MACDs' in c]
        macd_line = latest[macd_cols[0]] if macd_cols else 0
        macd_sig = latest[sig_cols[0]] if sig_cols else 0

        score = 0
        reasons = []
        vol_ratio = vol / avg_vol if avg_vol > 0 else 0
        if vol_ratio > 2.0: score += 30; reasons.append(f"Vol {vol_ratio:.1f}x")
        elif vol_ratio > 1.5: score += 15; reasons.append(f"Vol {vol_ratio:.1f}x")
        change_pct = ((close - prev_close) / prev_close) * 100
        if change_pct > 3.0: score += 30; reasons.append(f"Naik {change_pct:.1f}%")
        elif change_pct > 1.0: score += 15; reasons.append(f"Naik {change_pct:.1f}%")
        if close > sma20: score += 20; reasons.append("Above MA20")
        if macd_line > macd_sig: score += 10; reasons.append("MACD Bullish")
        if 50 <= rsi <= 70: score += 10; reasons.append(f"RSI {rsi:.0f}")

        return {"Ticker": ticker, "Harga": close, "Perubahan (%)": change_pct,
                "Volume Ratio": vol_ratio, "RSI": rsi, "Skor": score, "Alasan": ", ".join(reasons)}
    except Exception:
        return None

all_tickers = get_all_tickers()
if not all_tickers:
    st.error(f"❌ File {EXCEL_PATH} tidak ditemukan. Jalankan import fundamental dulu.")
    st.stop()

progress = load_progress()
scanned_tickers = set(progress.keys())
remaining_tickers = [t for t in all_tickers if t not in scanned_tickers]

st.info(f"📊 Total Saham di Database: **{len(all_tickers)}** | Sudah Dipindai: **{len(scanned_tickers)}** | Sisa: **{len(remaining_tickers)}**")

col1, col2 = st.columns(2)
with col1:
    min_score = st.slider("Minimal Skor (Filter Hasil):", 30, 100, 50, 5)
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    show_partial = st.checkbox("Tampilkan Hasil Parsial (Live)", value=True)

# --- TAMPILKAN HASIL YANG SUDAH ADA ---
if progress:
    df_progress = pd.DataFrame(list(progress.values()))
    df_top = df_progress[df_progress['Skor'] >= min_score].sort_values(by='Skor', ascending=False)
    
    if not df_top.empty:
        st.subheader(f"🏆 Hasil Sementara: {len(df_top)} Saham Berpotensi")
        def color_score(val):
            if val >= 70: return 'background-color: #10b981; color: white; font-weight: bold;'
            elif val >= 50: return 'background-color: #f59e0b; color: white; font-weight: bold;'
            return 'background-color: #3b82f6; color: white;'
        styled = df_top.style.format({
            "Harga": "Rp {:,.0f}", "Perubahan (%)": "{:+.2f}%",
            "Volume Ratio": "{:.2f}x", "RSI": "{:.1f}", "Skor": "{:.0f}"
        }).map(color_score, subset=['Skor'])
        st.dataframe(styled, use_container_width=True, hide_index=True)

st.divider()

# --- TOMBOL AKSI ---
col_a, col_b, col_c = st.columns(3)
with col_a:
    btn_scan = st.button("🚀 Lanjutkan Pindai (Sisa)", type="primary", use_container_width=True)
with col_b:
    btn_scan_all = st.button("🔄 Pindai Ulang Semua", use_container_width=True)
with col_c:
    btn_reset = st.button("🗑️ Hapus Progres", use_container_width=True)

if btn_reset:
    if os.path.exists(PROGRESS_FILE):
        os.remove(PROGRESS_FILE)
    st.success("Progres dihapus. Silakan refresh halaman.")
    st.stop()

if btn_scan_all:
    if os.path.exists(PROGRESS_FILE):
        os.remove(PROGRESS_FILE)
    progress = {}
    scanned_tickers = set()
    remaining_tickers = all_tickers
    st.warning("Memulai pemindaian ulang dari nol...")

if btn_scan or btn_scan_all:
    total = len(remaining_tickers)
    if total == 0:
        st.success("🎉 Semua saham sudah dipindai!")
    else:
        progress_bar = st.progress(0)
        status_text = st.empty()
        partial_table = st.empty()
        start_time = time.time()
        
        for i, ticker in enumerate(remaining_tickers):
            elapsed = time.time() - start_time
            avg_per_stock = elapsed / (i + 1) if i > 0 else 0
            eta = avg_per_stock * (total - i - 1)
            eta_min = eta / 60
            
            status_text.text(f"⏳ Memindai {ticker}... ({i+1}/{total}) | ETA: {eta_min:.1f} menit")
            
            res = scan_stock(ticker)
            progress[ticker] = res if res else {"Ticker": ticker, "Skor": 0, "Alasan": "Tidak ada data"}
            save_progress(progress)
            
            # Tampilkan top 5 sementara setiap 10 saham
            if show_partial and i % 10 == 0 and i > 0:
                df_partial = pd.DataFrame([v for v in progress.values() if isinstance(v.get('Skor'), (int, float))])
                if not df_partial.empty:
                    df_p_top = df_partial.sort_values(by='Skor', ascending=False).head(5)
                    partial_table.dataframe(df_p_top[['Ticker', 'Skor', 'Alasan']], hide_index=True)
            
            progress_bar.progress((i + 1) / total)
            time.sleep(0.1)  # Jeda untuk hindari rate-limit
            
        end_time = time.time()
        status_text.empty()
        progress_bar.empty()
        partial_table.empty()
        st.success(f"✅ Selesai! Total waktu: {(end_time - start_time)/60:.1f} menit.")
        st.rerun()

# --- TOMBOL EXPORT ---
if progress:
    st.divider()
    df_all = pd.DataFrame(list(progress.values()))
    csv = df_all.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Hasil Lengkap (CSV)",
        data=csv,
        file_name=f"potential_gainers_{time.strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
    )
