import streamlit as st
import subprocess
import os
import httpx
import glob

st.set_page_config(page_title="Health Check", layout="wide")
st.title("🩺 System Health Check")
st.markdown("Cek otomatis status semua halaman & service eksternal.")

PAGES_DIR = "/home/server/idx-super-app/pages"
VENV_PY = "/home/server/idx-super-app/venv/bin/python"

# === SECTION 1: Cek syntax semua page ===
st.header("1️⃣ Syntax Check (Semua Halaman)")

import ast

page_files = sorted(glob.glob(f"{PAGES_DIR}/*.py"))
syntax_ok = []
syntax_err = []

for f in page_files:
    name = os.path.basename(f)
    if name.startswith("_disabled_"):
        continue
    try:
        with open(f, "r", encoding="utf-8", errors="ignore") as fh:
            ast.parse(fh.read(), filename=f)
        syntax_ok.append(name)
    except SyntaxError as e:
        syntax_err.append((name, f"SyntaxError line {e.lineno}: {e.msg}"))
    except Exception as e:
        syntax_err.append((name, f"Error: {e}"))
col1, col2 = st.columns(2)
col1.metric("✅ Syntax OK", len(syntax_ok))
col2.metric("❌ Syntax Error", len(syntax_err), delta_color="inverse")

if syntax_err:
    with st.expander(f"❌ {len(syntax_err)} file error", expanded=True):
        for name, err in syntax_err:
            st.error(f"**{name}**")
            st.code(err, language="text")

# === SECTION 2: Cek external services ===
st.header("2️⃣ External Services")

services = {
    "Streamlit Main (8502)": "http://localhost:8502",
    "jv-idx-mcp (8000)": "http://localhost:8000/mcp",
    "BOZ Next.js (3000)": "http://192.168.161.1:3000",
    "BursaLens Frontend (3050)": "http://localhost:3050",
    "IDX-UI (3001)": "http://192.168.161.1:3001",
    "Adimology (3003)": "http://localhost:3003",
    "AMAQDE (3005)": "http://localhost:3005",
    "Niskava (20128)": "http://localhost:20128",
    "STACN (8504)": "http://localhost:8504",
}

cols = st.columns(3)
for i, (name, url) in enumerate(services.items()):
    with cols[i % 3]:
        try:
            # MCP server — butuh POST, 406 = hidup
            if "8000" in url or "mcp" in url.lower():
                r = httpx.post(
                    url,
                    json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                    headers={"Content-Type": "application/json",
                             "Accept": "application/json, text/event-stream"},
                    timeout=5
                )
                if r.status_code in (200, 406):
                    st.success(f"✅ {name} (MCP hidup)")
                else:
                    st.warning(f"⚠️ {name} (HTTP {r.status_code})")
            else:
                # Web/API biasa — 404/401/403 = server hidup
                r = httpx.get(url, timeout=5, follow_redirects=True)
                if r.status_code < 500:
                    st.success(f"✅ {name} (HTTP {r.status_code})")
                else:
                    st.warning(f"⚠️ {name} (HTTP {r.status_code})")
        except Exception:
            st.error(f"❌ {name} (mati)")

# === SECTION 3: Cek file konfigurasi penting ===
st.header("3️⃣ File Konfigurasi")

config_files = {
    "stock_data.db": "/home/server/idx-super-app/stock_data.db",
    "Hermes .env": "/home/server/hermes-agent/.env",
    "STACN data": "/home/server/idx-super-app/data_stacn",
    "scraper.py": "/home/server/idx-super-app/scraper.py",
}

for name, path in config_files.items():
    if os.path.exists(path):
        size = os.path.getsize(path) if os.path.isfile(path) else "-"
        st.success(f"✅ {name} ({size} bytes)" if size != "-" else f"✅ {name} (folder)")
    else:
        st.warning(f"⚠️ {name} — tidak ditemukan")

# === SECTION 4: Ringkasan ===
st.header("📊 Ringkasan")
total = len(syntax_ok) + len(syntax_err)
if syntax_err:
    st.error(f"**{len(syntax_err)}/{total}** halaman error syntax. Cek detail di atas.")
else:
    st.success(f"**{len(syntax_ok)} halaman** lolos syntax check. ✅")
    st.info("Untuk cek runtime error, lihat `streamlit.log` atau klik halaman satu per satu.")

# === SECTION 5: Tombol refresh log ===
st.header("4️⃣ Log Streamlit Terbaru")
if st.button("🔄 Refresh Log"):
    st.rerun()

try:
    with open("/home/server/idx-super-app/streamlit.log") as f:
        lines = f.readlines()[-30:]
    errors = [l for l in lines if any(k in l.lower() for k in ["error", "traceback", "exception"])]
    if errors:
        st.error(f"⚠️ {len(errors)} error di 30 baris terakhir log")
        st.code("".join(errors), language="text")
    else:
        st.success("✅ Tidak ada error di 30 baris terakhir log")
except Exception as e:
    st.warning(f"Tidak bisa baca log: {e}")
