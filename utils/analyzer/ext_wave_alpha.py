"""wave-alpha — Elliott Wave analysis via CLI.

Menjalankan `wave-alpha analyze <ticker>` dan parse output.
Requires: wave-alpha CLI installed (pip install wave-alpha).
"""
import json
import subprocess
import re
import streamlit as st


@st.cache_data(ttl=3600, show_spinner=False)
def compute_wave_alpha(tk):
    """Run wave-alpha analyze for a ticker. Return parsed wave counts."""
    tk_upper = tk.replace(".JK", "").upper()

    # Try multiple CLI invocations — wave-alpha entry point variations
    output = None
    last_error = None
    attempts = [
        # 1. Direct CLI command (installed via pip entry point)
        ["wave-alpha", "analyze", tk_upper],
        ["wavealpha", "analyze", tk_upper],
        # 2. Python -m with cli module
        ["python3", "-m", "wave_alpha.cli", "analyze", tk_upper],
        # 3. Python -m with different paths
        ["python3", "-c", "from wave_alpha.cli import app; app()", "analyze", tk_upper],
    ]

    for cmd in attempts:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if r.returncode == 0 and r.stdout.strip():
                output = r.stdout
                break
            last_error = r.stderr or r.stdout
        except FileNotFoundError:
            last_error = f"command not found: {cmd[0]}"
            continue
        except subprocess.TimeoutExpired:
            last_error = "timeout"
            continue

    if output is None:
        return {"_error": f"wave-alpha CLI tidak bisa dijalankan (last: {str(last_error)[:100]})"}

    # Try to parse JSON output
    results = {"WA.Ticker": tk_upper}

    # Look for JSON in output
    try:
        # Cari blok JSON
        json_match = re.search(r'\{.*\}', output, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            if isinstance(data, dict):
                for key in ["top_count", "coherence", "signal", "entry", "stop", "target", "r_multiple"]:
                    if key in data:
                        results[f"WA.{key}"] = data[key]
    except Exception:
        pass

    # Fallback: parse text output for key info
    if "WA.top_count" not in results:
        # Cari pattern di text
        if "impulse" in output.lower():
            results["WA.Pattern"] = "impulse"
        elif "zigzag" in output.lower():
            results["WA.Pattern"] = "zigzag"
        elif "flat" in output.lower():
            results["WA.Pattern"] = "flat"
        elif "triangle" in output.lower():
            results["WA.Pattern"] = "triangle"
        elif "diagonal" in output.lower():
            results["WA.Pattern"] = "diagonal"

        # Cari coherence
        coh_match = re.search(r'coherence[:\s]+([0-9.]+)', output, re.IGNORECASE)
        if coh_match:
            results["WA.Coherence"] = float(coh_match.group(1))

    if len(results) <= 1:
        # Tidak ada hasil yang bisa di-parse
        return {"_error": f"wave-alpha tidak menghasilkan output yang bisa di-parse (raw: {output[:100]})"}

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"wave-alpha — {tk}"
    return results
