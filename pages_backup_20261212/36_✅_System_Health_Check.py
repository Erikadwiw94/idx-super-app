import streamlit as st
import os
import re
import socket
import subprocess
import pandas as pd

st.set_page_config(page_title="System Health Check", page_icon="✅", layout="wide")
st.title("✅ System Health Check (Full Diagnostics)")
st.write("Memeriksa semua halaman, service (port), dan dependensi secara otomatis.")
st.divider()

# --- DEFINISI SERVICE (PORT) YANG HARUS JALAN ---
SERVICES = {
    "Streamlit Utama": 8502,
    "Quant Research": 8507,
    "Stock Analyst (appv1)": 8503,
    "BOZ NextJS": 21526,
    "IDX-UI (Vite)": 5173,
    "jv-idx-mcp (MCP)": 8000,
    "Saftrade (N/A)": None,
    "Sentimeter Backend": 3001,
    "Sentimeter Frontend": 3000,
    "Bursarium": 52061,
    "IDX-API": 52060,
    "Auto News": 3131,
}

def check_port(port):
    if port is None:
        return "N/A"
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=0.5):
            return "🟢 Online"
    except:
        return "🔴 Offline"

def check_syntax(filepath):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        compile(content, filepath, "exec")
        return "🟢 OK"
    except SyntaxError as e:
        return f"❌ Syntax Error (Line {e.lineno})"
    except Exception as e:
        return f"❌ Error: {str(e)[:30]}"

def check_imports(filepath):
    """Deteksi import library yang mungkin belum terinstall."""
    missing = []
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    imports = re.findall(r'^(?:from|import)\s+([a-zA-Z_][\w]*)', content, re.MULTILINE)
    ignore = ['streamlit', 'os', 'sys', 're', 'json', 'time', 'datetime', 'asyncio', 'subprocess']
    for lib in set(imports):
        if lib in ignore or lib.startswith('_'):
            continue
        try:
            __import__(lib)
        except ImportError:
            missing.append(lib)
    return missing

# --- CEK SEMUA HALAMAN ---
PAGES_DIR = "pages"
pages = sorted([f for f in os.listdir(PAGES_DIR) if f.endswith(".py")])

page_health = []
for p in pages:
    filepath = os.path.join(PAGES_DIR, p)
    syntax_status = check_syntax(filepath)
    missing_libs = check_imports(filepath) if "🟢" in syntax_status else ["(skip)"]
    page_health.append({
        "Halaman": p,
        "Sintaks": syntax_status,
        "Library Kurang": ", ".join(missing_libs) if missing_libs else "-"
    })

df_pages = pd.DataFrame(page_health)

# --- CEK SEMUA SERVICE ---
service_health = []
for name, port in SERVICES.items():
    status = check_port(port)
    service_health.append({
        "Service": name,
        "Port": port if port else "N/A",
        "Status": status
    })
df_services = pd.DataFrame(service_health)

# --- TAMPILKAN RINGKASAN ---
st.subheader("📊 Ringkasan")
total_pages = len(df_pages)
ok_pages = len(df_pages[df_pages["Sintaks"].str.contains("🟢")])
error_pages = total_pages - ok_pages
online_services = len(df_services[df_services["Status"].str.contains("🟢")])
offline_services = len(df_services[df_services["Status"].str.contains("🔴")])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Halaman", total_pages)
c2.metric("Halaman OK", ok_pages, delta=f"{error_pages} Error" if error_pages > 0 else "Semua OK", delta_color="inverse" if error_pages > 0 else "normal")
c3.metric("Service Online", online_services)
c4.metric("Service Offline", offline_services, delta_color="inverse")

st.divider()

# --- TABEL SERVICE ---
st.subheader("🌐 Status Service (Port)")
st.dataframe(
    df_services.style.map(
        lambda v: "background-color: rgba(16,185,129,0.2); color: #10b981" if "🟢" in str(v) 
        else ("background-color: rgba(239,68,68,0.2); color: #ef4444" if "🔴" in str(v) else ""),
        subset=["Status"]
    ),
    use_container_width=True, hide_index=True
)

st.divider()

# --- TABEL HALAMAN ---
st.subheader(f"📄 Status {total_pages} Halaman")
filter_error = st.checkbox("Hanya tampilkan yang Error / Butuh Setup", value=False)
if filter_error:
    df_display = df_pages[~df_pages["Sintaks"].str.contains("🟢")]
else:
    df_display = df_pages

st.dataframe(
    df_display.style.map(
        lambda v: "background-color: rgba(16,185,129,0.2); color: #10b981" if "🟢" in str(v) 
        else ("background-color: rgba(239,68,68,0.2); color: #ef4444" if "❌" in str(v) or "🔴" in str(v) else "background-color: rgba(236,201,75,0.2)"),
        subset=["Sintaks"]
    ),
    use_container_width=True, hide_index=True
)

st.divider()
st.info("💡 **Tips:** Untuk menyalakan service yang offline, gunakan menu **Project Hub** atau jalankan perintah di terminal sesuai dokumentasi masing-masing proyek.")
