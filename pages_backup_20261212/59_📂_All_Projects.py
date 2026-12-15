import streamlit as st
import os
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="All Projects", page_icon="📂", layout="wide")
st.title("📂 All Projects & Directories")
st.write("Daftar semua folder di `/home/server/` beserta tipenya, status integrasi, dan metadata.")
st.divider()

BASE_DIR = "/home/server"
SKIP_FOLDERS = [".cache", ".config", "backups", "data", "projects", "backtest-env", ".git", ".vscode", "__pycache__", "venv", ".venv"]

# ============================================================
# DAFTAR PROJECT YANG SUDAH TERINTEGRASI DENGAN STREAMLIT
# ============================================================
INTEGRATED = {
    "IDX-UI": "💎 IDX UI",
    "IDX-API": "🏦 IDX API",
    "Saftrade": "🎯 Saftrade",
    "Stock-Market-Analyst": "📊 Stock Analyst",
    "ai-saham": "🤖 AI Saham",
    "auto-news": "📰 Auto News",
    "bursarium": "💰 Bursarium",
    "idx-bei": "📊 idx-bei",
    "idx-fundamental-analysis": "📊 Fundamental UI",
    "idx-quant-research-platform": "📄 Quant Research",
    "idx-super-app": "🏠 (This App)",
    "idx-transaction-summary": "🗄️ IDX Broker Summary",
    "idxlens": "📑 IDXLens",
    "jv-idx-mcp": "📡 Broker Summary Live",
    "maverick-mcp": "🦅 Maverick MCP",
    "sentimeter": "🤖 Sentimeter",
    "stock_mcp": "🏦 Stock MCP Pro",
    "stockai": "🧠 StockAI",
    "idx-stock-analysis": "📈 Saham Analyze",
    "Pulse-CLI": "🚀 Pulse CLI",
    "BOZ": "🚀 BOZ NextJS",
    "idx-quant-signal": "📄 Quant Signal",
    "idx-sectors-2030": "📊 Sectors 2030",
    "idx-skor-risiko": "📊 Skor Risiko",
    "idx-stocks-dashboard": "🖥️ Stocks Dashboard",
    "idx-trading-system": "🎯 Trading System",
    "idx-whale-tracker": "🐋 Whale Tracker",
    "swing-screener": "📊 Swing Screener",
    "stock-prediction-STACN": "🔮 Stock Prediction",
    "stock-trading-bot": "🤖 Trading Bot",    "idx_dataset": "📊 idx_dataset",

}

@st.cache_data(ttl=300)
def scan_projects():
    projects = []
    if not os.path.exists(BASE_DIR):
        return []
    for name in sorted(os.listdir(BASE_DIR)):
        path = os.path.join(BASE_DIR, name)
        if not os.path.isdir(path):
            continue
        if name in SKIP_FOLDERS or name.startswith("."):
            continue
        
        # Deteksi tipe project
        has_python = any(os.path.exists(os.path.join(path, f)) for f in ["requirements.txt", "pyproject.toml", "setup.py", "Pipfile"])
        has_node = os.path.exists(os.path.join(path, "package.json"))
        has_go = os.path.exists(os.path.join(path, "go.mod"))
        has_rust = os.path.exists(os.path.join(path, "Cargo.toml"))
        has_docker = any(os.path.exists(os.path.join(path, f)) for f in ["Dockerfile", "docker-compose.yml", "docker-compose.yaml"])
        has_readme = os.path.exists(os.path.join(path, "README.md"))
        
        # Deteksi framework
        framework = ""
        if has_node:
            try:
                with open(os.path.join(path, "package.json")) as f:
                    pkg = f.read()
                if "next" in pkg: framework = "Next.js"
                elif "react" in pkg: framework = "React"
                elif "vue" in pkg: framework = "Vue"
                elif "express" in pkg: framework = "Express"
                elif "vite" in pkg: framework = "Vite"
                elif "bun" in pkg: framework = "Bun"
                else: framework = "Node.js"
            except:
                framework = "Node.js"
        elif has_python:
            try:
                if os.path.exists(os.path.join(path, "pyproject.toml")):
                    with open(os.path.join(path, "pyproject.toml")) as f:
                        toml = f.read()
                    if "streamlit" in toml: framework = "Streamlit"
                    elif "fastapi" in toml: framework = "FastAPI"
                    elif "flask" in toml: framework = "Flask"
                    elif "django" in toml: framework = "Django"
                    else: framework = "Python"
                elif os.path.exists(os.path.join(path, "requirements.txt")):
                    with open(os.path.join(path, "requirements.txt")) as f:
                        req = f.read().lower()
                    if "streamlit" in req: framework = "Streamlit"
                    elif "fastapi" in req: framework = "FastAPI"
                    elif "flask" in req: framework = "Flask"
                    elif "django" in req: framework = "Django"
                    else: framework = "Python"
            except:
                framework = "Python"
        elif has_go:
            framework = "Go"
        elif has_rust:
            framework = "Rust"
        
        # Hitung ukuran folder (tanpa venv/node_modules/.git)
        try:
            total_size = 0
            for root, dirs, files in os.walk(path):
                if any(skip in root for skip in ["node_modules", "venv", ".git", ".venv", "__pycache__", "dist", "build"]):
                    dirs[:] = []  # skip subtree
                    continue
                for f in files:
                    try:
                        total_size += os.path.getsize(os.path.join(root, f))
                    except:
                        pass
            size_str = f"{total_size / (1024*1024):.1f} MB" if total_size < 1024*1024*1024 else f"{total_size/(1024*1024*1024):.2f} GB"
        except:
            size_str = "?"
        
        # Last modified
        try:
            mtime = os.path.getmtime(path)
            modified = datetime.fromtimestamp(mtime).strftime("%d %b %Y")
        except:
            modified = "?"
        
        projects.append({
            "Status": "✅ Terintegrasi" if name in INTEGRATED else "🆕 Belum",
            "Nama": name,
            "Tipe": framework or "Other",
            "🐍": "✅" if has_python else "",
            "⬢": "✅" if has_node else "",
            "🐹": "✅" if has_go else "",
            "🦀": "✅" if has_rust else "",
            "🐳": "✅" if has_docker else "",
            "📖": "✅" if has_readme else "",
            "Ukuran": size_str,
            "Terakhir Diubah": modified,
            "Streamlit Menu": INTEGRATED.get(name, "-"),
        })
    return projects

with st.spinner("Scanning /home/server/..."):
    projects = scan_projects()

if not projects:
    st.error("Tidak ada folder ditemukan di /home/server/")
    st.stop()

df = pd.DataFrame(projects)

# ============================================================
# STATISTIK
# ============================================================
total = len(df)
integrated = len(df[df["Status"] == "✅ Terintegrasi"])
not_integrated = total - integrated

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Folder", total)
c2.metric("Terintegrasi", integrated)
c3.metric("Belum", not_integrated)
c4.metric("Python/Node/Go", f"{len(df[df['Tipe'].isin(['Python','Streamlit','FastAPI','Flask','Django','Node.js','Next.js','React','Vue','Bun','Go','Rust'])])}")

st.divider()

# ============================================================
# FILTER
# ============================================================
col1, col2, col3 = st.columns(3)
with col1:
    search = st.text_input("🔍 Cari nama project:", "")
with col2:
    type_filter = st.selectbox("Filter Tipe:", ["Semua"] + sorted(df["Tipe"].unique().tolist()))
with col3:
    status_filter = st.selectbox("Filter Status:", ["Semua", "✅ Terintegrasi", "🆕 Belum"])

filtered = df.copy()
if search:
    filtered = filtered[filtered["Nama"].str.contains(search, case=False)]
if type_filter != "Semua":
    filtered = filtered[filtered["Tipe"] == type_filter]
if status_filter != "Semua":
    filtered = filtered[filtered["Status"] == status_filter]

st.write(f"### 📊 Menampilkan **{len(filtered)}** dari **{len(df)}** project")

# ============================================================
# TABEL UTAMA
# ============================================================
st.dataframe(
    filtered[["Status", "Nama", "Tipe", "🐍", "⬢", "🐹", "🐳", "📖", "Ukuran", "Terakhir Diubah", "Streamlit Menu"]],
    use_container_width=True,
    hide_index=True,
    height=600
)

# ============================================================
# DETAIL PER PROJECT (EXPANDER)
# ============================================================
st.divider()
st.subheader("🔍 Detail Per Project")

# Pilih project untuk lihat detail
selected = st.selectbox("Pilih project untuk melihat detail:", filtered["Nama"].tolist() if not filtered.empty else [])

if selected:
    path = os.path.join(BASE_DIR, selected)
    st.markdown(f"### 📁 `{path}`")
    
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Isi Folder (Top 20):**")
        try:
            items = sorted(os.listdir(path))[:20]
            for item in items:
                full = os.path.join(path, item)
                icon = "📁" if os.path.isdir(full) else "📄"
                st.write(f"{icon} {item}")
        except Exception as e:
            st.error(f"Error: {e}")
    
    with col2:
        # Tampilkan README jika ada
        readme_path = os.path.join(path, "README.md")
        if os.path.exists(readme_path):
            st.write("**README.md (preview):**")
            try:
                with open(readme_path, "r", encoding="utf-8") as f:
                    content = f.read()[:1000]
                st.code(content, language="markdown")
            except Exception as e:
                st.error(f"Error membaca README: {e}")
        else:
            st.info("Tidak ada README.md")
    
    # Deteksi perintah menjalankan
    st.write("**💡 Cara Menjalankan (Otomatis):**")
    if os.path.exists(os.path.join(path, "package.json")):
        try:
            with open(os.path.join(path, "package.json")) as f:
                import json
                pkg = json.load(f)
            scripts = pkg.get("scripts", {})
            if scripts:
                for name, cmd in scripts.items():
                    st.code(f"cd {path} && npm run {name}   # {cmd}")
        except:
            st.code(f"cd {path} && npm run dev")
    elif os.path.exists(os.path.join(path, "pyproject.toml")) or os.path.exists(os.path.join(path, "requirements.txt")):
        st.code(f"cd {path}\n# Aktifkan venv (jika ada)\npython main.py  # atau streamlit run app.py")
    elif os.path.exists(os.path.join(path, "go.mod")):
        st.code(f"cd {path} && go run .")
    else:
        st.info("Tidak ada instruksi menjalankan otomatis. Cek README.")

# ============================================================
# DOWNLOAD
# ============================================================
st.divider()
csv = df.to_csv(index=False).encode('utf-8')
st.download_button(
    label="📥 Download Daftar Semua Project (CSV)",
    data=csv,
    file_name=f"all_projects_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
    mime="text/csv",
)

st.caption(f"📅 Scan terakhir: {datetime.now().strftime('%d %b %Y %H:%M:%S')} | 📁 Base: {BASE_DIR}")
