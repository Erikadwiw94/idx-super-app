"""Multi-ticker bandar screen — scan 100 saham top untuk akumulasi/distribusi.

Command yang dipakai:
    idx -o json bandar screen --preset big-accumulation
    idx -o json bandar screen --preset accumulation --period 1w --limit 25
    idx -o json bandar screen --preset distribution --period 1d
    idx -o json bandar screen --preset foreign-accumulation --top 5

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import json
import subprocess
import pandas as pd
import streamlit as st


IDX_BIN = "idx"

PRESETS = {
    "big-accumulation":  "Top-N net ≥ +15% (akumulasi besar)",
    "accumulation":      "Top-N net ≥ +5% (akumulasi)",
    "distribution":      "Top-N net ≤ -5% (distribusi)",
    "big-distribution":  "Top-N net ≤ -15% (distribusi besar)",
    "quiet-accumulation": "Akumulasi saat harga flat/turun",
    "quiet-distribution": "Distribusi saat harga flat/naik",
    "foreign-accumulation": "Akumulasi + foreign net buy ≥ +5%",
    "below-bandar":      "Akumulasi di bawah harga rata-rata top buyer",
}

PERIODS = ["1d", "1w", "1m", "3m"]
TOPS = [1, 3, 5, 10]


def _run_idx_json(args, timeout=120):
    """Jalankan idx -o json, return dict atau dict dengan _error."""
    try:
        r = subprocess.run(
            [IDX_BIN, "-o", "json"] + list(args),
            capture_output=True, text=True, timeout=timeout
        )
    except FileNotFoundError:
        return {"_error": "idx CLI tidak ditemukan"}
    except subprocess.TimeoutExpired:
        return {"_error": f"timeout {timeout}s"}

    stdout = (r.stdout or "").strip()
    if not stdout:
        return {"_error": f"no output (rc={r.returncode})", "_stderr": (r.stderr or "")[:200]}

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError as e:
        return {"_error": f"bukan JSON: {e}"}

    if isinstance(data, dict) and "error" in data:
        err = data["error"]
        return {"_error": err.get("message", str(err))[:200]}

    return data


@st.cache_data(ttl=600, show_spinner=False)
def compute_bandar_screen(preset="accumulation", period="1w", top=5, limit=25):
    """Scan saham top IDX untuk akumulasi/distribusi.

    Returns: dict {rows: list, summary: {...}, _error?: str}
    """
    args = [
        "bandar", "screen",
        "--preset", preset,
        "--period", period,
        "--top", str(top),
        "--limit", str(limit),
    ]
    data = _run_idx_json(args, timeout=180)
    if "_error" in data:
        return data

    rows = data.get("data") or []
    if isinstance(rows, dict):
        rows = rows.get("rows", []) or []

    if not rows:
        return {"rows": [], "summary": {}, "_warning": "Hasil kosong — coba preset lain atau periode berbeda"}

    # Build DataFrame-ready list
    cleaned = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        cleaned.append({
            "symbol": row.get("symbol") or row.get("code", "?"),
            "name": str(row.get("name", ""))[:30],
            "net_value_B": (row.get("net_value") or 0) / 1e9 if row.get("net_value") else None,
            "net_pct": row.get("net_pct"),
            "fpct": row.get("fpct") or row.get("foreign_net_pct"),
            "gain_pct": row.get("gain_pct") or row.get("gain"),
            "chg_pct": row.get("chg_pct") or row.get("change_pct"),
            "phase": row.get("phase", ""),
            "signal": row.get("signal", ""),
            "price": row.get("price"),
        })

    summary = {
        "preset": preset,
        "period": period,
        "top": top,
        "count": len(cleaned),
        "fetched_at": data.get("fetched_at", "?"),
    }
    return {"rows": cleaned, "summary": summary}
