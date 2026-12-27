"""Multi-ticker market screener via `idx stocks screen`.

Filter keys: pe, pbv, ps, peg, div, mcap, roe, roa, dy, beta, price, chg, vol, etc.
Filter syntax: "pe<10,div>5,mcap>5T"

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import json
import subprocess
import pandas as pd
import streamlit as st


IDX_BIN = "idx"

# Preset filter kombinasi
PRESETS = {
    "value_dividend": {
        "label": "💎 Value Dividend — PE rendah + Dividend tinggi",
        "filter": "pe<12,div>4,mcap>1T",
    },
    "blue_chip_value": {
        "label": "🏦 Blue Chip Value — Large cap murah",
        "filter": "mcap>10T,pe<15",
    },
    "high_growth": {
        "label": "🚀 High Growth — PE tinggi, mcap besar",
        "filter": "mcap>5T,pe>15,pe<40,roe>15",
    },
    "deep_value": {
        "label": "🕳️ Deep Value — PE sangat rendah, PBV < 1",
        "filter": "pe<8,pbv<1,mcap>500B",
    },
    "momentum_strong": {
        "label": "⚡ Momentum Strong — Gain tinggi + volume",
        "filter": "chg>5,mcap>1T,vol>10M",
    },
    "low_volatility": {
        "label": "🛡️ Low Volatility — Beta rendah, dividend tinggi",
        "filter": "beta<0.8,div>3,mcap>2T",
    },
    "large_cap": {
        "label": "🏛️ Large Cap — 50 saham terbesar",
        "filter": "mcap>20T",
    },
    "small_cap_value": {
        "label": "💠 Small Cap Value — Mid/Small cap murah",
        "filter": "mcap>500B,mcap<5T,pe<10",
    },
}

# Filter individual untuk custom
FILTER_KEYS = [
    ("pe", "PE ratio", "pe<15"),
    ("pbv", "PBV", "pbv<2"),
    ("div", "Dividend yield (%)", "div>3"),
    ("mcap", "Market cap (IDR)", "mcap>1T"),
    ("roe", "ROE (%)", "roe>15"),
    ("chg", "Daily change (%)", "chg>3"),
    ("price", "Price (IDR)", "price<5000"),
    ("beta", "Beta", "beta<1"),
]


def _run_idx_json(args, timeout=180):
    """Jalankan idx -o json, return dict."""
    try:
        r = subprocess.run(
            [IDX_BIN, "-o", "json"] + list(args),
            capture_output=True, text=True, timeout=timeout
        )
    except FileNotFoundError:
        return {"_error": "idx CLI tidak ditemukan (install: npm i -g ihsg-cli)"}
    except subprocess.TimeoutExpired:
        return {"_error": f"timeout {timeout}s — scan terlalu banyak"}

    stdout = (r.stdout or "").strip()
    if not stdout:
        return {"_error": f"no output (rc={r.returncode})", "_stderr": (r.stderr or "")[:300]}

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as e:
        return {"_error": f"bukan JSON: {e}", "_raw": stdout[:200]}

    if isinstance(data, dict) and "error" in data:
        err = data["error"]
        return {"_error": err.get("message", str(err))[:200]}

    return data


@st.cache_data(ttl=300, show_spinner=False)
def compute_market_screen(filter_str="pe<15,mcap>1T", top_n=20):
    """Scan market dengan filter.

    Args:
        filter_str: string filter (e.g. "pe<10,div>5,mcap>5T")
        top_n: jumlah saham yang ditampilkan

    Returns: dict {rows: list, count: int, filter: str, _error?: str}
    """
    args = [
        "stocks", "screen",
        "-f", filter_str,
        "-n", str(top_n),
    ]
    data = _run_idx_json(args, timeout=240)
    if "_error" in data:
        return data

    rows = data.get("data") or []
    if isinstance(rows, dict):
        rows = rows.get("rows") or rows.get("results") or []

    cleaned = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        cleaned.append({
            "symbol": row.get("symbol") or row.get("code", "?"),
            "name": str(row.get("name", ""))[:30],
            "price": row.get("price"),
            "pe": row.get("pe") or row.get("pe_ttm"),
            "pbv": row.get("pbv") or row.get("price_to_book"),
            "div_pct": row.get("div") or row.get("dividend_yield"),
            "mcap_T": (row.get("mcap") or row.get("market_cap") or 0) / 1e12 if (row.get("mcap") or row.get("market_cap")) else None,
            "chg_pct": row.get("chg") or row.get("change_pct"),
            "volume": row.get("vol") or row.get("volume"),
            "roe": row.get("roe"),
        })

    return {
        "rows": cleaned,
        "count": len(cleaned),
        "filter": filter_str,
        "fetched_at": data.get("fetched_at", "?"),
    }
