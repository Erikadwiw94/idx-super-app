"""Option pricing & Greeks via stochastic-engine (Black-Scholes)."""
import numpy as np
import streamlit as st
from stochastic_engine import BlackScholes


@st.cache_data(ttl=600, show_spinner=False)
def compute_options(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float)
    last = float(close.iloc[-1])

    # Estimasi volatilitas historis (annualized)
    returns = close.pct_change().dropna()
    sigma = float(returns.std() * np.sqrt(252))
    if sigma <= 0 or np.isnan(sigma):
        sigma = 0.25  # fallback

    r = 0.05  # risk-free rate (asumsi)
    T = 1.0   # 1 tahun

    results = {
        "OPT.Spot": last,
        "OPT.Sigma_Annual": sigma,
        "OPT.RiskFree": r,
    }

    # ATM, OTM 5%, OTM 10%
    strikes = [
        ("ATM", last),
        ("OTM5", last * 1.05),
        ("OTM10", last * 1.10),
    ]

    for label, K in strikes:
        try:
            opt = BlackScholes(S=last, K=K, T=T, r=r, sigma=sigma)
            results[f"OPT.{label}.Strike"] = K
            results[f"OPT.{label}.Price"] = float(opt.price)
            results[f"OPT.{label}.Delta"] = float(opt.delta)
            results[f"OPT.{label}.Gamma"] = float(opt.gamma)
            results[f"OPT.{label}.Vega"] = float(opt.vega)
            results[f"OPT.{label}.Theta"] = float(opt.theta)
        except Exception:
            pass

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"stochastic-engine — {tk}"
    return results
