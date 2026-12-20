"""fzn0x/idx CLI wrapper — live IDX data via `idx -o json ...`.

Fungsi yang jalan tanpa login (data dari Yahoo/MSN):
  - compute_fzn_quote(tk)           → harga, PE, div yield, mkt cap, volume
  - compute_fzn_technical(tk)       → RSI, MACD, MA, signal
  - compute_fzn_fundamental(tk)     → PE, ROE, margin, beta
  - compute_fzn_market_overview()   → IHSG + breadth + gainers/losers

Fungsi yang butuh Stockbit login (via `idx stockbit login --manual`):
  - compute_fzn_broker_summary(tk)  → top 10 broker per sisi (50-69 brokers)
  - compute_fzn_bandar_detect(tk)   → fase akumulasi/distribusi + tiers + top brokers

Data dari idx.co.id (foreign/market foreign/brokers) diblokir Cloudflare —
skip, karena DB Excel sudah punya data foreign EOD.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import json
import subprocess
import pandas as pd
import numpy as np
import streamlit as st


IDX_BIN = "idx"  # di PATH via npm/cargo


def _run_idx(args, timeout=60):
    """Jalankan `idx -o json <args>`, return dict atau dict dengan _error."""
    try:
        r = subprocess.run(
            [IDX_BIN, "-o", "json"] + list(args),
            capture_output=True, text=True, timeout=timeout
        )
    except FileNotFoundError:
        return {"_error": "idx CLI tidak ditemukan. Install: npm i -g ihsg-cli"}
    except subprocess.TimeoutExpired:
        return {"_error": f"idx timeout {timeout}s untuk {args[:2]}"}

    stdout = (r.stdout or "").strip()
    if not stdout:
        return {"_error": f"idx: no output (rc={r.returncode})", "_stderr": (r.stderr or "")[:200]}

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as e:
        return {"_error": f"idx output bukan JSON: {e}", "_raw": stdout[:200]}

    if isinstance(data, dict) and "error" in data:
        err = data["error"]
        return {"_error": err.get("message", str(err))[:200],
                "_code": err.get("code", "?")}

    return data


# =========================================================================
# Command yang berhasil tanpa login
# =========================================================================

@st.cache_data(ttl=180, show_spinner=False)
def compute_fzn_quote(tk):
    """Quote live (delay ~15 menit). Price, PE, Div, MktCap, volume."""
    data = _run_idx(["stocks", "quote", tk], timeout=30)
    if not data or "_error" in data:
        return data or {"_error": "no data"}

    rows = data.get("data") or []
    if not rows:
        return {"_error": "quote kosong"}
    q = rows[0] if isinstance(rows, list) else rows

    results = {
        "FZN.Price": q.get("price"),
        "FZN.Change": q.get("change"),
        "FZN.Change_%": q.get("change_pct"),
        "FZN.Prev_Close": q.get("previous_close"),
        "FZN.Open": q.get("open"),
        "FZN.High": q.get("day_high"),
        "FZN.Low": q.get("day_low"),
        "FZN.Volume": q.get("volume"),
        "FZN.AvgVol_3m": q.get("avg_volume_3m"),
        "FZN.MktCap": q.get("market_cap"),
        "FZN.PE_Trailing": q.get("pe_trailing"),
        "FZN.PE_Forward": q.get("pe_forward"),
        "FZN.PBV": q.get("price_to_book"),
        "FZN.DivYield_%": q.get("dividend_yield"),
        "FZN.EPS": q.get("eps"),
        "FZN.Name": q.get("name"),
    }
    results = {k: v for k, v in results.items() if v is not None and v != ""}
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"fzn0x/idx quote — {data.get('fetched_at', '?')}"
    results["_provider"] = data.get("provider")
    return results


@st.cache_data(ttl=300, show_spinner=False)
def compute_fzn_technical(tk):
    """Technical summary dari `idx stocks technical`."""
    data = _run_idx(["stocks", "technical", tk], timeout=45)
    if not data or "_error" in data:
        return data or {"_error": "no data"}

    results = {}
    d = data.get("data") or {}

    def _flat(obj, prefix=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                key = f"{prefix}{k}" if prefix else k
                if isinstance(v, (dict, list)):
                    _flat(v, f"{key}.")
                elif isinstance(v, (int, float, str, bool)) and v not in (None, ""):
                    results[f"FZN.{key}"] = v
        elif isinstance(obj, list):
            for i, item in enumerate(obj[:20]):
                _flat(item, f"{prefix}{i}.")

    _flat(d)
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"fzn0x/idx technical — {data.get('fetched_at', '?')}"
    return results


@st.cache_data(ttl=300, show_spinner=False)
def compute_fzn_fundamental(tk):
    """Fundamental summary dari `idx stocks fundamental`."""
    data = _run_idx(["stocks", "fundamental", tk], timeout=45)
    if not data or "_error" in data:
        return data or {"_error": "no data"}

    results = {}
    d = data.get("data") or {}

    def _flat(obj, prefix=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                key = f"{prefix}{k}" if prefix else k
                if isinstance(v, (dict, list)):
                    _flat(v, f"{key}.")
                elif isinstance(v, (int, float, str, bool)) and v not in (None, ""):
                    results[f"FZN.{key}"] = v
        elif isinstance(obj, list):
            for i, item in enumerate(obj[:20]):
                _flat(item, f"{prefix}{i}.")

    _flat(d)
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"fzn0x/idx fundamental — {data.get('fetched_at', '?')}"
    return results


@st.cache_data(ttl=300, show_spinner=False)
def compute_fzn_market_overview():
    """Market overview: IHSG + breadth + top gainers/losers/most active/heavyweights."""
    data = _run_idx(["market", "overview"], timeout=60)
    if not data or "_error" in data:
        return data or {"_error": "no data"}

    results = {}
    d = data.get("data") or {}

    results["MARKET.As_Of"] = d.get("as_of")
    results["MARKET.State"] = d.get("market_state")
    results["MARKET.Universe"] = d.get("universe")
    results["MARKET.Quoted"] = d.get("quoted")
    results["MARKET.Advancing"] = d.get("advancing")
    results["MARKET.Declining"] = d.get("declining")
    results["MARKET.Unchanged"] = d.get("unchanged")
    results["MARKET.Turnover"] = d.get("turnover")

    idx_data = d.get("index") or {}
    if isinstance(idx_data, dict):
        results["MARKET.IHSG"] = idx_data.get("close") or idx_data.get("value") or idx_data.get("last")
        results["MARKET.IHSG_Chg"] = idx_data.get("change")
        results["MARKET.IHSG_Chg_%"] = idx_data.get("change_pct") or idx_data.get("pct_change")

    for key in ("gainers", "losers", "most_active", "heavyweights"):
        items = d.get(key) or []
        if isinstance(items, list) and items:
            results[f"MARKET.{key}_count"] = len(items)
            top = items[0] if isinstance(items[0], dict) else {}
            sym = top.get("symbol", "")
            chg = top.get("change_pct", "")
            results[f"MARKET.top_{key}"] = f"{sym} ({chg}%)" if chg != "" else sym

    results = {k: v for k, v in results.items() if v is not None and v != ""}
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"fzn0x/idx market — {data.get('fetched_at', '?')}"
    return results


# =========================================================================
# Command yang butuh Stockbit login
# =========================================================================

@st.cache_data(ttl=300, show_spinner=False)
def compute_fzn_broker_summary(tk):
    """Broker summary top 10 buyers/sellers (Stockbit).
    
    Returns:
        dict dengan scalar FZN.BROKER.* (untuk render_all)
        + _buyers_top10 (list untuk tabel UI)
        + _sellers_top10 (list untuk tabel UI)
    """
    data = _run_idx(["broker", tk], timeout=60)
    if not data or "_error" in data:
        return data or {"_error": "no data"}

    rows = data.get("data") or []
    if not rows:
        return {"_error": "broker summary kosong"}
    d = rows[0] if isinstance(rows, list) else rows

    buyers_full = d.get("buyers") or []
    sellers_full = d.get("sellers") or []

    results = {
        "FZN.BROKER.symbol": d.get("symbol"),
        "FZN.BROKER.name": d.get("name"),
        "FZN.BROKER.date_from": d.get("from"),
        "FZN.BROKER.date_to": d.get("to"),
        "FZN.BROKER.total_value": d.get("total_value"),
        "FZN.BROKER.total_lots": d.get("total_lots"),
        "FZN.BROKER.foreign_net_value": d.get("foreign_net_value"),
        "FZN.BROKER.average_price": d.get("average_price"),
        "FZN.BROKER.buyer_count": d.get("buyer_count"),
        "FZN.BROKER.seller_count": d.get("seller_count"),
        "FZN.BROKER.source": d.get("source"),
        # Internal lists — tidak ditampilkan render_all (prefix _)
        "_buyers_top10": buyers_full[:10],
        "_sellers_top10": sellers_full[:10],
    }

    results = {k: v for k, v in results.items()
               if v is not None and v != "" and v != []}

    # Hitung scalar count (bukan list, bukan metadata)
    results["_count"] = sum(
        1 for k, v in results.items()
        if not k.startswith("_") and not isinstance(v, list)
    )
    results["_source"] = f"Stockbit broker summary — {data.get('fetched_at', '?')}"
    return results


@st.cache_data(ttl=300, show_spinner=False)
def compute_fzn_bandar_detect(tk):
    """Bandar detect — phase, signal, tiers, top brokers (Stockbit).
    
    Returns:
        dict dengan scalar FZN.BANDAR.* (untuk render_all)
        + _tiers (list tier 1/3/5/10)
        + _buyers (list top 5)
        + _sellers (list top 5)
        + _reasons (list alasan dari Stockbit)
    """
    data = _run_idx(["bandar", "detect", tk], timeout=60)
    if not data or "_error" in data:
        return data or {"_error": "no data"}

    rows = data.get("data") or []
    if not rows:
        return {"_error": "bandar detect kosong"}
    d = rows[0] if isinstance(rows, list) else rows

    results = {
        "FZN.BANDAR.symbol": d.get("symbol"),
        "FZN.BANDAR.name": d.get("name"),
        "FZN.BANDAR.period": d.get("period"),
        "FZN.BANDAR.date_from": d.get("from"),
        "FZN.BANDAR.date_to": d.get("to"),
        "FZN.BANDAR.signal": d.get("signal"),
        "FZN.BANDAR.phase": d.get("phase"),
        "FZN.BANDAR.net_value": d.get("net_value"),
        "FZN.BANDAR.net_lots": d.get("net_lots"),
        "FZN.BANDAR.net_pct": d.get("net_pct"),
        "FZN.BANDAR.price": d.get("price"),
        "FZN.BANDAR.price_change_pct": d.get("price_change_pct"),
        "FZN.BANDAR.bandar_average": d.get("bandar_average"),
        "FZN.BANDAR.bandar_gain_pct": d.get("bandar_gain_pct"),
        "FZN.BANDAR.total_value": d.get("total_value"),
        "FZN.BANDAR.total_lots": d.get("total_lots"),
        "FZN.BANDAR.foreign_net_value": d.get("foreign_net_value"),
        "FZN.BANDAR.foreign_net_pct": d.get("foreign_net_pct"),
        # Internal lists
        "_tiers": d.get("tiers") or [],
        "_buyers": d.get("buyers") or [],
        "_sellers": d.get("sellers") or [],
        "_reasons": d.get("reasons") or [],
    }

    results = {k: v for k, v in results.items()
               if v is not None and v != "" and v != []}

    results["_count"] = sum(
        1 for k, v in results.items()
        if not k.startswith("_") and not isinstance(v, list)
    )
    results["_source"] = f"Stockbit bandar detect — {data.get('fetched_at', '?')}"
    return results
