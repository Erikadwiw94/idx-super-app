import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import date, timedelta, datetime
import requests

st.set_page_config(page_title="Multi-Stock Analysis", page_icon="📈", layout="wide")
st.title("📈 Multi-Stock Analysis")
st.write("Analisis komparatif multi-saham, korelasi, dan visualisasi (Yahoo Chart API langsung).")
st.divider()

# --- PANEL PARAMETER ---
col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    tickers_input = st.text_input("Daftar Saham (pisahkan dengan koma):", value="BBCA, TLKM, ASII").upper()
with col2:
    start_date = st.date_input("Tanggal Mulai:", value=date.today() - timedelta(days=365))
with col3:
    end_date = st.date_input("Tanggal Akhir:", value=date.today())

st.divider()

@st.cache_data(ttl=300)
def fetch_yahoo_chart(ticker, start_dt, end_dt):
    """Ambil data dari Yahoo Chart API langsung (tanpa yfinance)."""
    start_ts = int(datetime.combine(start_dt, datetime.min.time()).timestamp())
    end_ts = int(datetime.combine(end_dt, datetime.min.time()).timestamp()) + 86400
    
    endpoints = [
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}.JK?period1={start_ts}&period2={end_ts}&interval=1d",
        f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker}.JK?period1={start_ts}&period2={end_ts}&interval=1d",
    ]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json",
    }
    
    for url in endpoints:
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code != 200:
                continue
            data = r.json()
            if "chart" not in data or "result" not in data["chart"] or not data["chart"]["result"]:
                continue
            
            result = data["chart"]["result"][0]
            timestamps = result.get("timestamp", [])
            quotes = result.get("indicators", {}).get("quote", [{}])[0]
            
            if not timestamps or not quotes.get("close"):
                continue
            
            df = pd.DataFrame({
                "Open": quotes.get("open"),
                "High": quotes.get("high"),
                "Low": quotes.get("low"),
                "Close": quotes.get("close"),
                "Volume": quotes.get("volume"),
            }, index=pd.to_datetime(timestamps, unit="s"))
            
            df = df.dropna(subset=['Close'])
            if len(df) > 0:
                return df
        except Exception:
            continue
    
    return pd.DataFrame()

if st.button("🔍 Analisis Multi-Saham", type="primary"):
    if start_date >= end_date:
        st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
        st.stop()

    tickers = [t.strip() for t in tickers_input.split(",") if t.strip()]
    if not tickers:
        st.error("Masukkan minimal 1 kode saham.")
        st.stop()

    with st.spinner(f"Mengunduh data {len(tickers)} saham..."):
        data_dict = {}
        failed = []
        
        progress = st.progress(0)
        for i, t in enumerate(tickers):
            progress.progress((i + 1) / len(tickers))
            df = fetch_yahoo_chart(t, start_date, end_date)
            if not df.empty:
                data_dict[t] = df
            else:
                failed.append(t)
        progress.empty()
        
        if not data_dict:
            st.error("❌ Tidak ada data yang berhasil diunduh untuk semua saham.")
            st.warning("**Penyebab:** IP server Anda kemungkinan sedang di-rate-limit Yahoo Finance.")
            st.info("""
            **Solusi:**
            1. Tunggu 10-30 menit, lalu coba lagi.
            2. Coba dengan saham likuid: `BBCA, BBRI, BMRI`.
            3. Gunakan halaman **📊 Fundamental UI** (data Excel lokal) atau **🚀 Potential Gainers**.
            """)
            st.stop()
        
        if failed:
            st.warning(f"⚠️ Gagal mengunduh: {', '.join(failed)}")
        
        st.success(f"✅ Berhasil mengunduh {len(data_dict)} saham. Data terakhir: **{list(data_dict.values())[0].index[-1].strftime('%d %b %Y')}**")

        # --- 1. PERBANDINGAN HARGA (NORMALIZED) ---
        st.subheader("📊 Perbandingan Harga (Normalized ke 100)")
        fig = go.Figure()
        colors = px.colors.qualitative.Set1
        
        for i, (t, df) in enumerate(data_dict.items()):
            normalized = (df['Close'] / df['Close'].iloc[0]) * 100
            fig.add_trace(go.Scatter(
                x=df.index, y=normalized, name=t,
                line=dict(color=colors[i % len(colors)], width=2)
            ))
        
        fig.update_layout(height=400, xaxis_title="Tanggal", yaxis_title="Index (Awal=100)", 
                          margin=dict(l=20, r=20, t=20, b=20), hovermode='x unified')
        st.plotly_chart(fig, use_container_width=True)

        # --- 2. RETURN COMPARISON ---
        st.subheader("💰 Perbandingan Return")
        returns = []
        for t, df in data_dict.items():
            total_return = ((df['Close'].iloc[-1] - df['Close'].iloc[0]) / df['Close'].iloc[0]) * 100
            # Volatilitas (std of daily returns, annualized)
            daily_ret = df['Close'].pct_change().dropna()
            volatility = daily_ret.std() * np.sqrt(252) * 100
            max_dd = ((df['Close'] / df['Close'].cummax()) - 1).min() * 100
            
            returns.append({
                "Ticker": t,
                "Harga Awal": df['Close'].iloc[0],
                "Harga Akhir": df['Close'].iloc[-1],
                "Total Return (%)": total_return,
                "Volatilitas (%)": volatility,
                "Max Drawdown (%)": max_dd,
            })
        
        df_returns = pd.DataFrame(returns).sort_values("Total Return (%)", ascending=False)
        
        def color_return(val):
            if isinstance(val, (int, float)):
                return f'color: {"#10b981" if val > 0 else "#ef4444"}; font-weight: bold;'
            return ''
        
        st.dataframe(
            df_returns.style
                .format({"Harga Awal": "Rp {:,.0f}", "Harga Akhir": "Rp {:,.0f}", 
                         "Total Return (%)": "{:+.2f}%", "Volatilitas (%)": "{:.2f}%", "Max Drawdown (%)": "{:.2f}%"})
                .map(color_return, subset=["Total Return (%)", "Max Drawdown (%)"]),
            use_container_width=True, hide_index=True
        )

        # --- 3. KORELASI ---
        if len(data_dict) >= 2:
            st.subheader("🔗 Korelasi antar Saham")
            
            # Gabungkan semua Close
            combined = pd.DataFrame({t: df['Close'] for t, df in data_dict.items()})
            combined = combined.dropna()
            corr_matrix = combined.pct_change().dropna().corr()
            
            fig_corr = px.imshow(
                corr_matrix, text_auto=".2f", aspect="auto",
                color_continuous_scale="RdYlGn", zmin=-1, zmax=1,
                labels=dict(color="Korelasi")
            )
            fig_corr.update_layout(height=400, margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig_corr, use_container_width=True)
            
            st.caption("💡 **Tips:** Korelasi mendekati +1 = bergerak searah. Mendekati -1 = berlawanan. Mendekati 0 = tidak berhubungan.")

        # --- 4. GRAFIK CANDLESTICK MASING-MASING ---
        st.subheader("📉 Grafik Individual (5 Hari Terakhir)")
        for t, df in data_dict.items():
            with st.expander(f"📊 {t} — Data 5 Hari Terakhir"):
                c1, c2 = st.columns([2, 1])
                with c1:
                    fig_ind = go.Figure(data=[go.Candlestick(
                        x=df.index[-30:], open=df['Open'].tail(30), high=df['High'].tail(30),
                        low=df['Low'].tail(30), close=df['Close'].tail(30), name=t
                    )])
                    fig_ind.update_layout(height=300, xaxis_rangeslider_visible=False, margin=dict(l=20, r=20, t=20, b=20))
                    st.plotly_chart(fig_ind, use_container_width=True)
                with c2:
                    st.dataframe(
                        df[['Open', 'High', 'Low', 'Close', 'Volume']].tail(5).style.format({
                            "Open": "Rp {:,.0f}", "High": "Rp {:,.0f}", "Low": "Rp {:,.0f}",
                            "Close": "Rp {:,.0f}", "Volume": "{:,.0f}"
                        }),
                        use_container_width=True
                    )
