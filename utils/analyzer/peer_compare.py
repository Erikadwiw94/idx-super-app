"""Peer comparison — bandingkan 2–5 saham side-by-side via `idx stocks compare`.

Command: idx -o json stocks compare BBCA BBRI BMRI
Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import json
import subprocess
import pandas as pd
import streamlit as st


IDX_BIN = "idx"


def _run_idx_json(args, timeout=90):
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


@st.cache_data(ttl=300, show_spinner=False)
def compute_peer_compare(tickers):
    """Bandingkan 2-5 saham.

    Args:
        tickers: list of ticker strings (e.g. ["BBCA","BBRI","BMRI"])
    
    Returns: dict {rows: list_of_dict, metrics: list, tickers: list, _error?: str}
    """
    if not tickers or len(tickers) < 2:
        return {"_error": "Minimal 2 ticker untuk compare"}
    if len(tickers) > 5:
        tickers = tickers[:5]

    args = ["stocks", "compare"] + list(tickers)
    data = _run_idx_json(args, timeout=90)
    if "_error" in data:
        return data

    rows = data.get("data") or []
    if not rows:
        return {"_error": "Hasil compare kosong", "_raw_keys": list(data.keys())}

    # Struktur bisa list per ticker atau dict per ticker
    # Coba parse dua format
    parsed = []
    if isinstance(rows, list):
        for item in rows:
            if isinstance(item, dict):
                parsed.append(item)
    elif isinstance(rows, dict):
        # Format: {BBCA: {...}, BBRI: {...}}
        for tk, vals in rows.items():
            if isinstance(vals, dict):
                row = {"symbol": tk}
                row.update(vals)
                parsed.append(row)

    if not parsed:
        return {"_error": "Format data tidak dikenali", "_raw": str(rows)[:300]}

    return {
        "rows": parsed,
        "tickers": tickers,
        "fetched_at": data.get("fetched_at", "?"),
        "source": data.get("provider", "?"),
    }
