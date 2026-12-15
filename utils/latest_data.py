"""Helper: ambil data terbaru dari Yahoo Finance dengan multi-strategy fallback."""
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta


@st.cache_data(ttl=600)
def get_latest_data(ticker, days_back=365):
    import yfinance as yf
    ticker_jk = f"{ticker}.JK"
    errors = []

    # Strategy 1: Ticker.history (paling update)
    try:
        df = yf.Ticker(ticker_jk).history(
            period="1y" if days_back > 30 else "1mo",
            auto_adjust=False
        )
        if df is not None and not df.empty:
            return df, "Ticker.history(period)", None
    except Exception as e:
        errors.append(f"Strategy 1: {e}")

    # Strategy 2: download dengan period
    try:
        df = yf.download(
            ticker_jk, period="1y", progress=False,
            auto_adjust=False, multi_level_index=False
        )
        if df is not None and not df.empty:
            return df, "yf.download(period)", None
    except Exception as e:
        errors.append(f"Strategy 2: {e}")

    # Strategy 3: download start/end
    try:
        end_date = datetime.now() + timedelta(days=1)
        start_date = end_date - timedelta(days=days_back)
        df = yf.download(
            ticker_jk,
            start=start_date.strftime("%Y-%m-%d"),
            end=end_date.strftime("%Y-%m-%d"),
            progress=False, auto_adjust=False,
            multi_level_index=False
        )
        if df is not None and not df.empty:
            return df, "yf.download(start/end)", None
    except Exception as e:
        errors.append(f"Strategy 3: {e}")

    return None, None, "; ".join(errors)


def show_price_with_age(df, ticker):
    """Tampilkan harga + umur data (stale warning)."""
    if df is None or df.empty:
        st.error(f"Tidak ada data untuk {ticker}")
        return
    last_date = df.index[-1]
    last_price = float(df["Close"].iloc[-1])
    days_ago = (datetime.now() - last_date.to_pydatetime()).days

    c1, c2, c3 = st.columns(3)
    c1.metric("Harga Terakhir", f"Rp {last_price:,.0f}")
    c2.metric("Tanggal Data", last_date.strftime("%d %b %Y"))
    c3.metric("Umur Data", f"{days_ago} hari",
              delta_color="normal" if days_ago <= 2 else "inverse")

    if days_ago > 3:
        st.warning(
            f"⚠️ Data terakhir {days_ago} hari lalu. "
            "Kemungkinan: weekend/libur BEI, atau Yahoo delay untuk saham IDX."
        )
