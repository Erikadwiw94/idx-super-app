import streamlit as st
import pandas as pd
import numpy as np
from curl_cffi import requests as curl_requests
import requests
from datetime import date, datetime, timedelta

st.set_page_config(page_title="IDX Market Summary", page_icon="📊", layout="wide")
st.title("📊 IDX Stock Analysis Dashboard")
st.write("Daily Market Summary: Top Gainers, Top Losers, Most Active")
st.divider()

# --- DATE PICKER ---
col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    selected_date = st.date_input("Select Date:", value=date.today(), max_value=date.today())
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    st.caption(f"📅 Tanggal dipilih: **{selected_date.strftime('%d %b %Y')}**")
with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🔍 Tampilkan Data", type="primary", use_container_width=True)

# --- API CALL ---
@st.cache_data(ttl=300)
def fetch_idx_data(date_str):
    """Coba ambil data dari API IDX."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
        "Referer": "https://www.idx.co.id/en/market-data/trading-summary/stock-summary/",
        "Origin": "https://www.idx.co.id",
    }
    url = f"https://www.idx.co.id/primary/TradingSummary/GetStockSummary?date={date_str}&start=0&length=9999"
    
    # Coba curl_cffi
    try:
        session = curl_requests.Session(impersonate="chrome")
        resp = session.get(url, headers=headers, timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("data"):
                return pd.DataFrame(data["data"]), "IDX API (Live)"
    except Exception:
        pass
    
    # Fallback requests
    try:
        resp = requests.get(url, headers=headers, timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("data"):
                return pd.DataFrame(data["data"]), "IDX API (Live)"
    except Exception:
        pass
    
    return None, "Gagal"

def fetch_with_retry(selected_date, max_retries=10):
    """Coba ambil data mundur sampai hari bursa sebelumnya."""
    current = selected_date
    for attempt in range(max_retries):
        # Skip weekend
        while current.weekday() >= 5:
            current -= timedelta(days=1)
        
        date_str = current.strftime("%Y%m%d")
        df, source = fetch_idx_data(date_str)
        if df is not None and not df.empty:
            return df, source, current, attempt
        
        current -= timedelta(days=1)
    
    return None, "Gagal (retry habis)", selected_date, max_retries

def generate_simulation(selected_date):
    """Generate data simulasi deterministic berdasarkan tanggal."""
    seed = int(selected_date.strftime("%Y%m%d"))
    np.random.seed(seed)
    
    tickers = [
        ("BBCA", "Bank Central Asia"), ("BBRI", "Bank Rakyat Indonesia"),
        ("BMRI", "Bank Mandiri"), ("TLKM", "Telkom Indonesia"),
        ("ASII", "Astra International"), ("BBNI", "Bank Negara Indonesia"),
        ("UNVR", "Unilever Indonesia"), ("ICBP", "Indofood CBP"),
        ("INDF", "Indofood Sukses Makmur"), ("GOTO", "GoTo Gojek Tokopedia"),
        ("ADRO", "Adaro Energy"), ("AMRT", "Sumber Alfaria Trijaya"),
        ("ANTM", "Aneka Tambang"), ("ARTO", "Bank Jago"),
        ("BRPT", "Barito Pacific"), ("BUKA", "Bukalapak"),
        ("CPIN", "Charoen Pokphand"), ("EMTK", "Elang Mahkota Teknologi"),
        ("EXCL", "XL Axiata"), ("GGRM", "Gudang Garam"),
        ("HRUM", "Harum Energy"), ("INCO", "Vale Indonesia"),
        ("INKP", "Indah Kiat Pulp"), ("ITMG", "Indo Tambangraya"),
        ("JPFA", "Japfa Comfeed"), ("JSMR", "Jasa Marga"),
        ("KLBF", "Kalbe Farma"), ("MDKA", "Merdeka Copper Gold"),
        ("MEDC", "Medco Energi"), ("PGAS", "Perusahaan Gas Negara"),
        ("PTBA", "Bukit Asam"), ("SMGR", "Semen Indonesia"),
        ("TBIG", "Tower Bersama"), ("TINS", "Timah"),
        ("TOWR", "Sarana Menara Nusantara"), ("TPIA", "Chandra Asri"),
        ("UNTR", "United Tractors"), ("ACES", "Aspirasi Hidup"),
        ("AKRA", "AKR Corporindo"), ("CTRA", "Ciputra Development"),
        ("SMRA", "Summarecon Agung"), ("PWON", "Pakuwon Jati"),
        ("BSDE", "Bumi Serpong Damai"), ("LPKR", "Lippo Karawaci"),
        ("MNCN", "Media Nusantara Citra"), ("SCMA", "Surya Citra Media"),
        ("ERAA", "Erajaya Swasembada"), ("MAPI", "Map Aktif Adiperkasa"),
    ]
    
    data = []
    for ticker, name in tickers:
        prev = float(np.random.uniform(500, 10000))
        persen = float(np.random.uniform(-10, 10))
        close = prev * (1 + persen / 100)
        change = close - prev
        volume = int(np.random.uniform(1e6, 5e8))
        value = int(volume * close)
        
        data.append({
            "StockCode": ticker,
            "StockName": name,
            "Previous": round(prev, 2),
            "Close": round(close, 2),
            "Change": round(change, 2),
            "Persen": round(persen, 2),
            "Volume": volume,
            "Value": value,
            "Frequency": int(np.random.uniform(1000, 50000)),
        })
    
    return pd.DataFrame(data), "Simulasi (API IDX tidak dapat diakses)"

def style_table(df):
    formats = {}
    if 'Close' in df.columns: formats['Close'] = 'Rp {:,.0f}'
    if 'Change' in df.columns: formats['Change'] = '{:+,.0f}'
    if 'Persen' in df.columns: formats['Persen'] = '{:+.2f}%'
    if 'Volume' in df.columns: formats['Volume'] = '{:,.0f}'
    if 'Value' in df.columns: formats['Value'] = 'Rp {:,.0f}'
    if 'Previous' in df.columns: formats['Previous'] = 'Rp {:,.0f}'
    if 'Frequency' in df.columns: formats['Frequency'] = '{:,.0f}'
    
    styled = df.style.format(formats)
    
    if 'Persen' in df.columns:
        def color_persen(val):
            if isinstance(val, (int, float)):
                if val > 0: return 'color: #10b981; font-weight: bold;'
                elif val < 0: return 'color: #ef4444; font-weight: bold;'
            return ''
        styled = styled.map(color_persen, subset=['Persen'])
    
    return styled

# --- MAIN LOGIC ---
if tombol:
    with st.spinner(f"Mengambil data untuk {selected_date.strftime('%d %b %Y')}..."):
        df, source, actual_date, retries = fetch_with_retry(selected_date)
        
        if df is None:
            df, source = generate_simulation(selected_date)
            actual_date = selected_date
            st.warning(f"⚠️ {source}")
        else:
            if retries > 0:
                st.info(f"ℹ️ Data untuk {selected_date.strftime('%d %b %Y')} belum tersedia. Menggunakan data terbaru: **{actual_date.strftime('%d %b %Y')}** ({retries} hari mundur).")
            st.success(f"✅ Data dari {source}")
        
        # Standarisasi kolom numerik
        for col in ['Persen', 'Change', 'Volume', 'Value', 'Close', 'Previous', 'Frequency']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        df = df.dropna(subset=['Persen'])
        
        # Summary
        total = len(df)
        up = len(df[df['Persen'] > 0])
        down = len(df[df['Persen'] < 0])
        unchanged = total - up - down
        
        st.subheader(f"📊 Market Summary for {actual_date.strftime('%Y-%m-%d')}")
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Saham", total)
        c2.metric("🟢 Naik", up)
        c3.metric("🔴 Turun", down)
        c4.metric("⚪ Stagnan", unchanged)
        
        st.divider()
        
        # Hitung Top 10
        gainers = df.sort_values('Persen', ascending=False).head(10).reset_index(drop=True)
        losers = df.sort_values('Persen', ascending=True).head(10).reset_index(drop=True)
        active_vol = df.sort_values('Volume', ascending=False).head(10).reset_index(drop=True)
        active_val = df.sort_values('Value', ascending=False).head(10).reset_index(drop=True)
        
        # Tabs
        tab1, tab2, tab3, tab4 = st.tabs([
            "🚀 Top 10 Gainers",
            "📉 Top 10 Losers",
            "📊 Most Active (Volume)",
            "💰 Most Active (Value)"
        ])
        
        with tab1:
            st.markdown("### 🚀 Top 10 Gainers")
            cols = ['StockCode', 'StockName', 'Close', 'Change', 'Persen', 'Volume']
            display = gainers[[c for c in cols if c in gainers.columns]].copy()
            display.insert(0, '#', range(1, len(display) + 1))
            st.dataframe(style_table(display), use_container_width=True, hide_index=True)
        
        with tab2:
            st.markdown("### 📉 Top 10 Losers")
            cols = ['StockCode', 'StockName', 'Close', 'Change', 'Persen', 'Volume']
            display = losers[[c for c in cols if c in losers.columns]].copy()
            display.insert(0, '#', range(1, len(display) + 1))
            st.dataframe(style_table(display), use_container_width=True, hide_index=True)
        
        with tab3:
            st.markdown("### 📊 Most Active by Volume")
            cols = ['StockCode', 'StockName', 'Close', 'Persen', 'Volume']
            display = active_vol[[c for c in cols if c in active_vol.columns]].copy()
            display.insert(0, '#', range(1, len(display) + 1))
            st.dataframe(style_table(display), use_container_width=True, hide_index=True)
        
        with tab4:
            st.markdown("### 💰 Most Active by Value")
            cols = ['StockCode', 'StockName', 'Close', 'Persen', 'Value']
            display = active_val[[c for c in cols if c in active_val.columns]].copy()
            display.insert(0, '#', range(1, len(display) + 1))
            st.dataframe(style_table(display), use_container_width=True, hide_index=True)
        
        st.divider()
        st.caption(f"📅 Data untuk {actual_date.strftime('%d %b %Y')} | Sumber: {source} | Total: {total} saham")
        
        # Download
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download Data Lengkap (CSV)",
            data=csv,
            file_name=f"idx_market_summary_{actual_date.strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )
