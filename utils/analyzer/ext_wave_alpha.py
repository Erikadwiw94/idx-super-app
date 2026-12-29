"""wave-alpha — Elliott Wave analysis via CLI.

API benar: wave-alpha analyze TICKER  (atau uv run wave-alpha analyze TICKER)
"""
import json
import subprocess
import re
import streamlit as st


@st.cache_data(ttl=3600, show_spinner=False)
def compute_wave_alpha(tk):
    """Run wave-alpha analyze for a ticker."""
    tk_upper = tk.replace(".JK", "").upper()

    # Coba beberapa invocation — wave-alpha CLI langsung
    output = None
    last_error = None

    for cmd in [
        ["wave-alpha", "analyze", tk_upper, "--json"],
        ["wave-alpha", "analyze", tk_upper],
    ]:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and r.stdout.strip():
                output = r.stdout
                break
            last_error = (r.stderr or r.stdout)[:150]
        except FileNotFoundError:
            last_error = "wave-alpha CLI tidak ditemukan"
            break
        except subprocess.TimeoutExpired:
            last_error = "timeout 120s"
            continue

    if output is None:
        return {"_error": f"wave-alpha CLI gagal: {str(last_error)[:100]}"}

    results = {"WA.Ticker": tk_upper}

    # Parse JSON output
    try:
        # Cari JSON di output
        data = json.loads(output)
        if isinstance(data, dict):
            for key in ["top_count", "coherence", "signal", "entry", "stop", "target", "r_multiple"]:
                if key in data and data[key] is not None:
                    results[f"WA.{key}"] = data[key]
    except json.JSONDecodeError:
        # Fallback: regex parse
        coh = re.search(r'coherence[:\s]+([0-9.]+)', output, re.IGNORECASE)
        if coh:
            results["WA.Coherence"] = float(coh.group(1))
        for pattern in ["impulse", "zigzag", "flat", "expanded_flat", "contracting_triangle", "ending_diagonal"]:
            if pattern in output.lower():
                results["WA.Pattern"] = pattern
                break

    if len(results) <= 1:
        return {"_error": f"wave-alpha output tidak bisa di-parse: {output[:100]}"}

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"wave-alpha — {tk}"
    return results
