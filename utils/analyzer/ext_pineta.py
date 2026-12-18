"""External indicators: pine_ta (TradingView-compatible).

CATATAN: pine_ta hanya punya 20 indikator (tidak ada SMA/EMA — di TradingView
itu fungsi built-in, bukan indicator). Untuk SMA/EMA pakai pandas_ta di page 100.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import pandas as pd
import numpy as np
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def fetch_prices_simple(tk):
    """Fetch OHLCV dari yfinance, multi-fallback."""
    try:
        import yfinance as yf
    except ImportError:
        return pd.DataFrame()

    try:
        from curl_cffi import requests as curl_requests
        s = curl_requests.Session(impersonate="chrome110")
        df = yf.Ticker(tk, session=s).history(period="1y", auto_adjust=False)
        if df is not None and not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            return df.dropna(subset=["Close"])
    except Exception:
        pass

    try:
        df = yf.download(tk, period="1y", progress=False, auto_adjust=False)
        if df is not None and not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            return df.dropna(subset=["Close"])
    except Exception:
        pass

    return pd.DataFrame()


def _safe_last(series):
    """Ambil nilai terakhir, return None kalau NaN."""
    try:
        v = series.iloc[-1]
        return None if pd.isna(v) else float(v)
    except Exception:
        return None


def _compute_pine_ta_impl(tk):
    """Implementasi inti (tanpa cache — untuk testing standalone)."""
    try:
        import pine_ta  # noqa: F401 — wajib import agar accessor .pine aktif
    except ImportError:
        return {"_error": "Install dulu: pip install pine_ta"}

    df = fetch_prices_simple(tk)
    if df is None or df.empty:
        return {"_error": f"Data harga kosong untuk {tk}"}
    if len(df) < 30:
        return {"_error": f"Data harga kurang — hanya {len(df)} bar, butuh minimal 30"}

    results = {}
    errors = []

    # === RSI ===
    for period in [9, 14, 21]:
        try:
            results[f"PINE.RSI_{period}"] = _safe_last(df.pine.rsi(period))
        except Exception as e:
            errors.append(f"RSI_{period}: {str(e)[:50]}")

    # === MACD ===
    try:
        macd_line, signal_line, hist = df.pine.macd()
        results["PINE.MACD"]        = _safe_last(macd_line)
        results["PINE.MACD_Signal"] = _safe_last(signal_line)
        results["PINE.MACD_Hist"]   = _safe_last(hist)
    except Exception as e:
        errors.append(f"MACD: {str(e)[:50]}")

    # === ATR ===
    for period in [14, 20]:
        try:
            results[f"PINE.ATR_{period}"] = _safe_last(df.pine.atr(period))
        except Exception as e:
            errors.append(f"ATR_{period}: {str(e)[:50]}")

    # === ADX ===
    for period in [14, 20]:
        try:
            results[f"PINE.ADX_{period}"] = _safe_last(df.pine.adx(period))
        except Exception as e:
            errors.append(f"ADX_{period}: {str(e)[:50]}")

    # === Bollinger Bands ===
    try:
        basis, upper, lower = df.pine.bollinger_bands(20, 2)
        results["PINE.BB_Basis"] = _safe_last(basis)
        results["PINE.BB_Upper"] = _safe_last(upper)
        results["PINE.BB_Lower"] = _safe_last(lower)
    except Exception as e:
        errors.append(f"BB: {str(e)[:50]}")

    # === CCI ===
    for period in [14, 20]:
        try:
            results[f"PINE.CCI_{period}"] = _safe_last(df.pine.cci(period))
        except Exception as e:
            errors.append(f"CCI_{period}: {str(e)[:50]}")

    # === MFI ===
    for period in [14]:
        try:
            results[f"PINE.MFI_{period}"] = _safe_last(df.pine.mfi(period))
        except Exception as e:
            errors.append(f"MFI_{period}: {str(e)[:50]}")

    # === ROC ===
    for period in [10, 20]:
        try:
            results[f"PINE.ROC_{period}"] = _safe_last(df.pine.roc(period))
        except Exception as e:
            errors.append(f"ROC_{period}: {str(e)[:50]}")

    # === Momentum ===
    try:
        results["PINE.Momentum_10"] = _safe_last(df.pine.momentum(10))
    except Exception as e:
        errors.append(f"Momentum: {str(e)[:50]}")

    # === Williams %R ===
    try:
        results["PINE.Williams_14"] = _safe_last(df.pine.williams_percent_range(14))
    except Exception as e:
        errors.append(f"Williams: {str(e)[:50]}")

    # === OBV ===
    try:
        results["PINE.OBV"] = _safe_last(df.pine.obv())
    except Exception as e:
        errors.append(f"OBV: {str(e)[:50]}")

    # === Awesome Oscillator ===
    try:
        results["PINE.Awesome_Osc"] = _safe_last(df.pine.awesome_oscillator())
    except Exception as e:
        errors.append(f"AO: {str(e)[:50]}")

    # === Stochastic ===
    try:
        res = df.pine.stochastic()
        if isinstance(res, tuple) and len(res) == 3:
            results["PINE.Stoch_K"] = _safe_last(res[0])
            results["PINE.Stoch_D"] = _safe_last(res[1])
            results["PINE.Stoch_J"] = _safe_last(res[2])
        elif isinstance(res, pd.DataFrame):
            for col in res.columns:
                results[f"PINE.Stoch_{col}"] = _safe_last(res[col])
    except Exception as e:
        errors.append(f"Stochastic: {str(e)[:50]}")

    # === Keltner Channels ===
    # TZ_KELTNER_FIX — pine_ta signature bisa 2 atau 3 argumen tergantung versi
    _keltner_ok = False
    for _args in [(20, 2), (20, 2, 10), (20,)]:
        try:
            res = df.pine.keltner_channels(*_args)
            if isinstance(res, tuple) and len(res) == 3:
                results["PINE.KC_Basis"] = _safe_last(res[0])
                results["PINE.KC_Upper"] = _safe_last(res[1])
                results["PINE.KC_Lower"] = _safe_last(res[2])
                _keltner_ok = True
                break
            elif isinstance(res, pd.DataFrame):
                for col in res.columns:
                    results[f"PINE.KC_{col}"] = _safe_last(res[col])
                _keltner_ok = True
                break
        except Exception:
            continue
    if not _keltner_ok:
        errors.append("Keltner: signature tidak cocok (coba 2, 3, atau 1 argumen)")

    # === True Range ===
    try:
        results["PINE.True_Range"] = _safe_last(df.pine.true_range())
    except Exception as e:
        errors.append(f"TrueRange: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:20]

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"pine_ta — {tk}"
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_pine_ta(tk):
    """Versi cached — dipanggil dari page 100."""
    return _compute_pine_ta_impl(tk)
