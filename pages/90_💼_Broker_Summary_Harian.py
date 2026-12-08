import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import subprocess
import os
import json

st.set_page_config(page_title="Broker Summary Harian", layout="wide")
st.title("💼 Broker Summary Harian IDX")
st.markdown("""
**Pantau pergerakan broker (Bandarmology) di BEI.**
Data bersifat **End-of-Day (EOD)** — diambil setelah bursa tutup.
""")

# === SIDEBAR: Konfigurasi ===
with st.sidebar:
    st.header("⚙️ Parameter")
    ticker = st.text_input("Kode Saham:", value="BBCA").upper()
    
    # Date picker
    default_date = datetime.now() - timedelta(days=1)
    while default_date.weekday() >= 5:  # Skip weekend
        default_date -= timedelta(days=1)
    
    selected_date = st.date_input("Tanggal:", value=default_date.date())
    date_str = selected_date.strftime("%Y%m%d")
    
    st.markdown("---")
    source = st.radio(
        "Sumber Data:",
        ["IDX Direct (curl_cffi)", "fzn0x/idx CLI", "Bursarium API"],
        index=0
    )
    
    run_btn = st.button("🔍 Ambil Data Broker", type="primary")


# === FUNGSI: Sumber 1 - Direct IDX ===
def fetch_direct_idx(ticker, date_str):
    try:
        from curl_cffi import requests
        url = "https://www.idx.co.id/primary/TradingSummary/GetBrokerSummary"
        params = {"date": date_str, "length": 9999, "start": 0}
        
        response = requests.get(url, params=params, impersonate="chrome110", timeout=20)
        
        if response.status_code != 200:
            return None, f"HTTP {response.status_code}: {response.text[:200]}"
        
        data = response.json()
        if not data.get("data"):
            return None, "Data kosong untuk tanggal tersebut (mungkin hari libur bursa)."
        
        df = pd.DataFrame(data["data"])
        # Filter by ticker (kolom biasanya 'StockCode' atau 'Code')
        code_col = next((c for c in df.columns if c.lower() in ['stockcode', 'code', 'stock']), None)
        if code_col:
            df = df[df[code_col].str.upper() == ticker]
        
        return df, None
    except Exception as e:
        return None, f"Exception: {e}"


# === FUNGSI: Sumber 2 - fzn0x/idx CLI ===
def fetch_fzn0x_idx(ticker, date_str):
    # Format tanggal: YYYY-MM-DD
    iso_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
    try:
        # Coba via Go binary
        result = subprocess.run(
            ["idx", "broker", ticker, "--date", iso_date, "-o", "json"],
            capture_output=True, text=True, timeout=30
        )
        
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout)
            return pd.DataFrame(data), None
        
        # Fallback: Coba via Docker
        result = subprocess.run(
            ["docker", "run", "--rm", "ghcr.io/fzn0x/idx:latest",
             "broker", ticker, "--date", iso_date, "-o", "json"],
            capture_output=True, text=True, timeout=60
        )
        
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout)
            return pd.DataFrame(data), None
        
        return None, result.stderr[:300]
    except FileNotFoundError:
        return None, "Perintah `idx` tidak ditemukan. Install via: go install github.com/fzn0x/idx@latest"
    except Exception as e:
        return None, f"Exception: {e}"


# === FUNGSI: Sumber 3 - Bursarium API ===
def fetch_bursarium(ticker, date_str):
    try:
        import requests as std_requests
        iso_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        # Endpoint: /trading/broker-summary?date=YYYY-MM-DD
        url = f"https://bursarium.sarbeh.com/trading/broker-summary?date={iso_date}"
        
        response = std_requests.get(url, timeout=15)
        
        if response.status_code != 200:
            return None, f"HTTP {response.status_code}: {response.text[:200]}"
        
        data = response.json()
        if "data" not in data or not data["data"]:
            return None, "Data kosong."
        
        df = pd.DataFrame(data["data"])
        # Filter ticker
        code_col = next((c for c in df.columns if c.lower() in ['stock_code', 'code', 'ticker']), None)
        if code_col:
            df = df[df[code_col].str.upper() == ticker]
        
        return df, None
    except Exception as e:
        return None, f"Exception: {e}"


# === MAIN LOGIC ===
if run_btn:
    with st.spinner(f"Mengambil data broker untuk {ticker} pada {date_str}..."):
        
        df = None
        error = None
        
        if source == "IDX Direct (curl_cffi)":
            df, error = fetch_direct_idx(ticker, date_str)
        elif source == "fzn0x/idx CLI":
            df, error = fetch_fzn0x_idx(ticker, date_str)
        elif source == "Bursarium API":
            df, error = fetch_bursarium(ticker, date_str)
        
        if df is not None and not df.empty:
            st.success(f"✅ Berhasil! {len(df)} baris data ditemukan.")
            
            # === METRIK RINGKASAN ===
            st.subheader(f"📊 Ringkasan Broker {ticker} — {date_str}")
            
            # Deteksi kolom secara otomatis
            cols = {c.lower(): c for c in df.columns}
            
            buy_col = next((cols[k] for k in cols if 'buy' in k and ('value' in k or 'val' in k)), None)
            sell_col = next((cols[k] for k in cols if 'sell' in k and ('value' in k or 'val' in k)), None)
            broker_col = next((cols[k] for k in cols if 'broker' in k or 'id' == k or 'code' == k and 'stock' not in k), None)
            
            if buy_col and sell_col and broker_col:
                # Convert to numeric
                df[buy_col] = pd.to_numeric(df[buy_col], errors='coerce').fillna(0)
                df[sell_col] = pd.to_numeric(df[sell_col], errors='coerce').fillna(0)
                df['Net'] = df[buy_col] - df[sell_col]
                
                # Top Buyers & Sellers
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("### 🟢 Top 10 Broker BELI")
                    top_buy = df.nlargest(10, buy_col)[[broker_col, buy_col, sell_col, 'Net']]
                    st.dataframe(top_buy, use_container_width=True)
                
                with col2:
                    st.markdown("### 🔴 Top 10 Broker JUAL")
                    top_sell = df.nlargest(10, sell_col)[[broker_col, buy_col, sell_col, 'Net']]
                    st.dataframe(top_sell, use_container_width=True)
                
                # === ANALISIS BANDARMOLOGY ===
                st.markdown("---")
                st.subheader("🧠 Analisis Bandarmology")
                
                total_buy = df[buy_col].sum()
                total_sell = df[sell_col].sum()
                net_total = total_buy - total_sell
                
                c1, c2, c3 = st.columns(3)
                c1.metric("Total Beli", f"Rp {total_buy:,.0f}")
                c2.metric("Total Jual", f"Rp {total_sell:,.0f}")
                c3.metric("Net Flow", f"Rp {net_total:,.0f}",
                          delta="🟢 Akumulasi" if net_total > 0 else "🔴 Distribusi")
                
                # Top 3 Broker whale
                if net_total > 0:
                    st.success(f"**🎯 Bandar Accumulator:** Broker {top_buy.iloc[0][broker_col]} dominan BELI (Rp {top_buy.iloc[0][buy_col]:,.0f})")
                else:
                    st.error(f"**🎯 Bandar Distributor:** Broker {top_sell.iloc[0][broker_col]} dominan JUAL (Rp {top_sell.iloc[0][sell_col]:,.0f})")
            
            st.markdown("---")
            st.subheader("📄 Data Lengkap (Raw)")
            st.dataframe(df, use_container_width=True, height=400)
            
            # Tombol download
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download CSV",
                data=csv,
                file_name=f"broker_summary_{ticker}_{date_str}.csv",
                mime="text/csv"
            )
            
        else:
            st.error(f"❌ Gagal mengambil data dari **{source}**")
            if error:
                st.code(error, language="text")
            
            st.info("""
            **💡 Troubleshooting:**
            1. **Direct IDX** diblokir Cloudflare? Coba ganti sumber ke **fzn0x/idx**.
            2. **fzn0x/idx** tidak ditemukan? Install dulu: `go install github.com/fzn0x/idx@latest`.
            3. **Bursarium** error? Instance publik mungkin sedang down.
            4. Pastikan tanggal **bukan hari libur bursa** (Sabtu/Minggu/tanggal merah).
            """)

st.markdown("---")
st.caption("⚠️ Data bersifat EOD. Untuk intraday real-time, dibutuhkan API broker berlisensi.")
