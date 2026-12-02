import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import date, timedelta

st.title("🕵️ Simulasi Bandarmology")
st.write("Simulasi data transaksi broker untuk latihan analisis. **Bukan data asli.**")
st.divider()

# --- PANEL PARAMETER ---
col1, col2, col3 = st.columns([1, 2, 1])
with col1:
    ticker_input = st.text_input("Kode Saham:", value="BBCA").upper()

with col2:
    default_start = date.today() - timedelta(days=365) - timedelta(days=30)
    default_end = date.today()
    
    date_range = st.date_input(
        "Pilih Rentang Periode:",
        value=(default_start, default_end),
        max_value=date.today()
    )
    
    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = default_start, default_end
        st.warning("Silakan pilih tanggal mulai dan tanggal selesai.")

with col3:
    seed_val = st.number_input("Seed (Random):", min_value=1, max_value=9999, value=42)
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("Simulasikan", type="primary", width="stretch")

st.divider()

if tombol:
    if start_date >= end_date:
        st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
        st.stop()

    # Buat tanggal-tanggal (hanya hari kerja / business days)
    dates = pd.date_range(start=start_date, end=end_date, freq='B')
    
    if len(dates) == 0:
        st.error("Rentang tanggal yang dipilih tidak memiliki hari bursa (Senin-Jumat).")
        st.stop()

    # Set Seed agar hasil konsisten
    np.random.seed(seed_val)

    # 1. Simulasi Harga (Random Walk)
    base_price = 5000
    price_changes = np.random.normal(0, 0.015, len(dates)) # volatilitas 1.5%
    prices = base_price * np.cumprod(1 + price_changes)

    # 2. Simulasi Volume
    volumes = np.random.randint(10000, 500000, size=len(dates))

    # 3. Simulasi Broker
    brokers = [f"{chr(65+i)}{chr(65+j)}" for i in range(5) for j in range(5)][:10] # 10 Broker (AA, AB, dll)
    buy_vol = np.random.randint(1000, 100000, size=10)
    sell_vol = np.random.randint(1000, 100000, size=10)
    
    # Hitung Nilai (dalam Rupiah)
    avg_price = np.mean(prices)
    buy_val = buy_vol * avg_price
    sell_val = sell_vol * avg_price
    net_val = buy_val - sell_val

    # DataFrame Broker
    df_broker = pd.DataFrame({
        'Broker': brokers,
        'Buy_Val': buy_val,
        'Sell_Val': sell_val,
        'Net_Val': net_val
    }).sort_values('Net_Val', ascending=False)

    total_buy = df_broker['Buy_Val'].sum()
    total_sell = df_broker['Sell_Val'].sum()
    total_net = total_buy - total_sell

    status_bandar = "🟢 Akumulasi" if total_net > 0 else "🔴 Distribusi"

    st.success(f"✅ Simulasi **{ticker_input}** — {start_date.strftime('%d %b %Y')} s/d {end_date.strftime('%d %b %Y')} — Seed: {seed_val}")

    # Metrik
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Beli", f"Rp {total_buy/1e9:.2f} M")
    c2.metric("Total Jual", f"Rp {total_sell/1e9:.2f} M")
    c3.metric("Net Value", f"Rp {total_net/1e9:.2f} M", status_bandar)
    c4.metric("Simulasi Harga Akhir", f"Rp {prices[-1]:,.0f}")

    st.divider()

    # --- PERINGKAT BROKER ---
    st.subheader("🏆 Peringkat Broker (berdasarkan Net Value)")
    col_akum, col_dist = st.columns(2)

    with col_akum:
        st.markdown("**🟢 Top 5 Akumulasi**")
        top_buy = df_broker.head(5)[['Broker', 'Net_Val']].copy()
        top_buy['Net_Val'] = top_buy['Net_Val'].map('Rp {:,.0f}'.format)
        st.dataframe(top_buy, hide_index=True, width="stretch")

    with col_dist:
        st.markdown("**🔴 Top 5 Distribusi**")
        top_sell = df_broker.tail(5).sort_values('Net_Val', ascending=True)[['Broker', 'Net_Val']].copy()
        top_sell['Net_Val'] = top_sell['Net_Val'].map('Rp {:,.0f}'.format)
        st.dataframe(top_sell, hide_index=True, width="stretch")

    # --- GRAFIK DISTRIBUSI NET VALUE ---
    st.subheader("📊 Distribusi Net Value per Broker")
    colors = ['green' if v > 0 else 'red' for v in df_broker['Net_Val']]
    
    fig = go.Figure(data=[go.Bar(
        x=df_broker['Broker'], 
        y=df_broker['Net_Val'],
        marker_color=colors
    )])
    fig.update_layout(height=400, margin=dict(l=20, r=20, t=20, b=20), yaxis_title="Net Value (Rp)")
    st.plotly_chart(fig, width="stretch")

    st.info("💡 Catatan: Ini adalah data simulasi dengan *seed* acak. Untuk data asli, gunakan menu **Broker Summary Live**.")
