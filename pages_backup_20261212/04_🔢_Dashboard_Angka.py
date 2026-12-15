import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta_classic as ta
from curl_cffi import requests as curl_requests
from datetime import date, timedelta, datetime

st.set_page_config(page_title="Dashboard Angka", page_icon="🔢", layout="wide")
st.title("🔢 Dashboard Indikator (Mode Angka)")
st.write("Melihat nilai terkini dari puluhan indikator tanpa membaca grafik.")
st.divider()

col1, col2 = st.columns([1, 2])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()
with col2:
    default_start = date.today() - timedelta(days=365)
    default_end = date.today()
    date_range = st.date_input("Pilih Rentang Periode:", value=(default_start, default_end), max_value=date.today())
    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = default_start, default_end
    st.caption(f"📅 {start_date.strftime('%d %b %Y')} s/d {end_date.strftime('%d %b %Y')} (Hari ini)")

st.divider()

@st.cache_data(ttl=300)
def get_data(t, start, end):
    """Ambil data via yf.download (tanpa Ticker) dengan 3 lapis fallback."""
    try:
        session = curl_requests.Session(impersonate="chrome")
        end_dt = datetime.strptime(end.strftime("%Y-%m-%d"), "%Y-%m-%d")
        end_inclusive = (end_dt + timedelta(days=1)).strftime("%Y-%m-%d")
        
        df = pd.DataFrame()
        method = ""
        
        # METODE 1: yf.download dengan start/end
        try:
            df = yf.download(f"{t}.JK", start=start.strftime("%Y-%m-%d"), end=end_inclusive, 
                             interval="1d", progress=False, threads=False, session=session)
            if not df.empty:
                method = "yf.download(start/end)"
        except Exception:
            pass
        
        # METODE 2: yf.download dengan period
        if df.empty:
            try:
                df = yf.download(f"{t}.JK", period="1y", interval="1d", 
                                 progress=False, threads=False, session=session)
                if not df.empty:
                    method = "yf.download(period=1y)"
            except Exception:
                pass
        
        # METODE 3: Tanpa session
        if df.empty:
            try:
                df = yf.download(f"{t}.JK", period="6mo", interval="1d", 
                                 progress=False, threads=False)
                if not df.empty:
                    method = "yf.download(no session)"
            except Exception:
                pass
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # PENTING: Buang baris NaN
        df = df.dropna(subset=['Close'])
        
        return df, method
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return pd.DataFrame(), "GAGAL"

def safe_metric(col, label, value, delta=None, fmt="{:,.0f}", prefix="Rp "):
    """Tampilkan metrik dengan aman (N/A jika NaN)."""
    if pd.isna(value):
        col.metric(label, "N/A")
    else:
        if delta is not None and not pd.isna(delta):
            col.metric(label, f"{prefix}{fmt.format(value)}", f"{delta:+.2f}%")
        else:
            col.metric(label, f"{prefix}{fmt.format(value)}")

if start_date >= end_date:
    st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
    st.stop()

with st.spinner(f"Menarik data {ticker_input}..."):
    df, method = get_data(ticker_input, start_date, end_date)

    if df.empty or len(df) < 2:
        st.error(f"❌ Data tidak ditemukan atau kurang dari 2 baris (0 baris).")
        st.warning("**Penyebab:** IP server Anda kemungkinan sedang di-rate-limit oleh Yahoo Finance, atau patch 'PatchedTicker' bermasalah.")
        st.info("""
        **Solusi:**
        1. Tunggu 10-30 menit, lalu coba lagi.
        2. Ganti saham lain (misal `BBRI`, `TLKM`).
        3. Gunakan halaman **📊 Fundamental UI** (data Excel lokal) atau **🚀 Potential Gainers** (data tersimpan).
        """)
        st.stop()

    # Hitung indikator
    df.ta.sma(length=20, append=True)
    df.ta.sma(length=50, append=True)
    df.ta.sma(length=200, append=True)
    df.ta.ema(length=20, append=True)
    df.ta.rsi(length=14, append=True)
    df.ta.macd(append=True)
    df.ta.bbands(length=20, std=2, append=True)
    df.ta.atr(length=14, append=True)

    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    st.success(f"✅ Data terakhir: **{df.index[-1].strftime('%d %b %Y')}** ({len(df)} baris) | Metode: {method}")
    st.subheader(f"📊 Nilai Indikator: {ticker_input}")
    
    # --- METRIK UTAMA ---
    price = latest['Close']
    change = ((price - prev['Close']) / prev['Close']) * 100 if prev['Close'] != 0 else 0
    
    c1, c2, c3, c4 = st.columns(4)
    safe_metric(c1, "Harga Penutupan", price, delta=change)
    
    rsi_col = [c for c in df.columns if c.startswith('RSI_')]
    if rsi_col:
        rsi_val = latest[rsi_col[0]]
        if pd.isna(rsi_val):
            c2.metric("RSI (14)", "N/A")
        else:
            status = "Overbought" if rsi_val > 70 else "Oversold" if rsi_val < 30 else "Netral"
            c2.metric("RSI (14)", f"{rsi_val:.2f}", status)
    
    if 'SMA_20' in df.columns:
        safe_metric(c3, "SMA 20", latest['SMA_20'])
    if 'SMA_50' in df.columns:
        safe_metric(c4, "SMA 50", latest['SMA_50'])
    
    c5, c6, c7, c8 = st.columns(4)
    if 'SMA_200' in df.columns:
        safe_metric(c5, "SMA 200", latest['SMA_200'])
    if 'EMA_20' in df.columns:
        safe_metric(c6, "EMA 20", latest['EMA_20'])
    if 'ATRr_14' in df.columns:
        atr_val = latest['ATRr_14']
        if pd.isna(atr_val):
            c7.metric("ATR (14)", "N/A")
        else:
            c7.metric("ATR (14)", f"{atr_val:.2f}")
    
    macd_col = [c for c in df.columns if c.startswith('MACD_') and 'MACDs' not in c and 'MACDh' not in c]
    macds_col = [c for c in df.columns if c.startswith('MACDs_')]
    if macd_col and macds_col:
        mv = latest[macd_col[0]]
        sv = latest[macds_col[0]]
        if pd.isna(mv) or pd.isna(sv):
            c8.metric("MACD", "N/A")
        else:
            c8.metric("MACD", f"{mv:.2f}", f"Sig: {sv:.2f}")
    
    st.divider()
    st.write("### Tabel Lengkap Indikator (5 Baris Terakhir)")
    cols_to_show = ['Open', 'High', 'Low', 'Close', 'Volume'] + [c for c in df.columns if c.startswith(('SMA_', 'EMA_', 'RSI_', 'MACD', 'BB', 'ATR'))]
    cols_to_show = [c for c in cols_to_show if c in df.columns]
    st.dataframe(df[cols_to_show].tail(5).style.format(precision=2), use_container_width=True)
