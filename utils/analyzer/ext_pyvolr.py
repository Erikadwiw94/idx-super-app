"""Option pricing & Greeks — pure numpy Black-Scholes-Merton.

Tidak bergantung pada pyvolr/stochastic-engine. Formula standar:
  d1 = (ln(S/K) + (r + σ²/2)·T) / (σ·√T)
  d2 = d1 - σ·√T
  Call = S·N(d1) - K·e^(-rT)·N(d2)

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import math
from math import log, sqrt, exp, pi

import numpy as np
import streamlit as st


def _norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / sqrt(2.0)))


def _norm_pdf(x):
    return exp(-0.5 * x * x) / sqrt(2.0 * pi)


def _black_scholes_call(S, K, T, r, sigma):
    """Call price + Greeks. Return dict."""
    if T <= 0 or sigma <= 0:
        return {
            "price": max(S - K, 0.0),
            "delta": 1.0 if S > K else 0.0,
            "gamma": 0.0, "vega": 0.0, "theta": 0.0,
        }
    d1 = (log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sqrt(T))
    d2 = d1 - sigma * sqrt(T)
    price = S * _norm_cdf(d1) - K * exp(-r * T) * _norm_cdf(d2)
    delta = _norm_cdf(d1)
    gamma = _norm_pdf(d1) / (S * sigma * sqrt(T))
    vega = S * _norm_pdf(d1) * sqrt(T)
    theta = (-S * _norm_pdf(d1) * sigma / (2 * sqrt(T))
             - r * K * exp(-r * T) * _norm_cdf(d2))
    return {
        "price": price, "delta": delta, "gamma": gamma,
        "vega": vega, "theta": theta,
    }


@st.cache_data(ttl=600, show_spinner=False)
def compute_pyvolr(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float)
    last = float(close.iloc[-1])

    # Estimasi volatilitas historis (annualized)
    returns = close.pct_change().dropna()
    sigma = float(returns.std() * sqrt(252))
    if sigma <= 0 or np.isnan(sigma):
        sigma = 0.25

    r = 0.05
    T = 1.0

    results = {
        "OPT.Spot": last,
        "OPT.Sigma_Annual": sigma,
        "OPT.RiskFree": r,
    }

    for label, K in [("ATM", last), ("OTM5", last * 1.05), ("OTM10", last * 1.10)]:
        try:
            g = _black_scholes_call(last, K, T, r, sigma)
            results[f"OPT.{label}.Strike"] = K
            results[f"OPT.{label}.Price"] = float(g["price"])
            results[f"OPT.{label}.Delta"] = float(g["delta"])
            results[f"OPT.{label}.Gamma"] = float(g["gamma"])
            results[f"OPT.{label}.Vega"] = float(g["vega"])
            results[f"OPT.{label}.Theta"] = float(g["theta"])
        except Exception:
            continue

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"Black-Scholes (numpy native) — {tk}"
    return results
