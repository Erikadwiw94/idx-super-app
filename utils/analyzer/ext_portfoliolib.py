"""portfolio-lib — 129 indikator + metrik risiko + analitik portofolio."""
import numpy as np
import streamlit as st
from portfolio_lib.indicators import TechnicalIndicators
from portfolio_lib.portfolio import RiskMetrics


@st.cache_data(ttl=600, show_spinner=False)
def compute_portfoliolib(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    volume = df["Volume"].astype(float).to_numpy()

    results = {}
    skipped = 0

    # Technical Indicators (staticmethods)
    ti_calls = [
        ("SMA_20", lambda: TechnicalIndicators.sma(close, 20)),
        ("SMA_50", lambda: TechnicalIndicators.sma(close, 50)),
        ("EMA_20", lambda: TechnicalIndicators.ema(close, 20)),
        ("EMA_50", lambda: TechnicalIndicators.ema(close, 50)),
        ("RSI_14", lambda: TechnicalIndicators.rsi(close, 14)),
        ("MACD", lambda: TechnicalIndicators.macd(close)),
        ("BBANDS", lambda: TechnicalIndicators.bollinger_bands(close, 20, 2)),
        ("ATR_14", lambda: TechnicalIndicators.atr(high, low, close, 14)),
        ("ADX_14", lambda: TechnicalIndicators.adx(high, low, close, 14)),
        ("CCI_14", lambda: TechnicalIndicators.cci(high, low, close, 14)),
        ("OBV", lambda: TechnicalIndicators.obv(close, volume)),
        ("STOCH", lambda: TechnicalIndicators.stochastic(high, low, close)),
    ]

    for label, fn in ti_calls:
        try:
            res = fn()
            if res is None:
                skipped += 1
                continue
            if isinstance(res, (tuple, list)):
                for i, item in enumerate(res):
                    if hasattr(item, "__len__") and len(item) > 0:
                        v = item[-1]
                        if not np.isnan(v):
                            results[f"PLIB.{label}.{i}"] = float(v)
            elif hasattr(res, "__len__") and len(res) > 0:
                v = res[-1]
                if not np.isnan(v):
                    results[f"PLIB.{label}"] = float(v)
        except Exception:
            skipped += 1

    # Risk Metrics (dari returns)
    try:
        returns = np.diff(close) / close[:-1]
        rm = RiskMetrics(returns)
        results["PLIB.VaR_95"] = float(rm.var_95(returns))
        results["PLIB.Volatility"] = float(np.std(returns) * np.sqrt(252))
        results["PLIB.Sharpe"] = float(np.mean(returns) / np.std(returns) * np.sqrt(252)) if np.std(returns) > 0 else None
    except Exception:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"portfolio-lib — {tk}"
    return results
