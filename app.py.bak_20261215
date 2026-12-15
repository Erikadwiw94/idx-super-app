import utils.global_patch
import streamlit as st
import os
import re

st.set_page_config(page_title="IDX Super Terminal", page_icon="⚡", layout="wide")

# --- CSS KHUSUS MOBILE ---
st.markdown("""
<style>
    /* 1. Sesuaikan padding untuk layar kecil */
    @media (max-width: 768px) {
        .block-container {
            padding-top: 1rem !important;
            padding-bottom: 1rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
        }
        
        /* 2. Kecilkan ukuran font judul agar tidak terlalu besar */
        h1 { font-size: 1.8rem !important; }
        h2 { font-size: 1.4rem !important; }
        h3 { font-size: 1.2rem !important; }
        
        /* 3. Paksa kolom untuk menumpuk (stack) secara vertikal */
        [data-testid="column"] {
            width: 100% !important;
            flex: 1 1 100% !important;
            min-width: 100% !important;
        }
        
        /* 4. Sesuaikan tombol agar lebih mudah disentuh */
        .stButton > button {
            width: 100% !important;
            padding: 12px !important;
            font-size: 1rem !important;
        }
        
        /* 5. Tabel agar bisa digeser (scroll) ke samping */
        .stDataFrame {
            overflow-x: auto !important;
            display: block !important;
        }
        
        /* 6. Sesuaikan tinggi grafik agar pas di layar HP */
        .js-plotly-plot {
            height: 400px !important;
        }
        
        /* 7. Perkecil padding sidebar agar tidak memakan tempat */
        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1rem !important;
        }
    }
</style>
""", unsafe_allow_html=True)
# -------------------------

PAGES_DIR = "pages"
pages = sorted([f for f in os.listdir(PAGES_DIR) if f.endswith(".py")])

page_list = []
for p in pages:
    match = re.match(r'^(\d+)_(.*)\.py$', p)
    if match:
        num, rest = match.groups()
        icon = "📄"
        title = rest.replace("_", " ").strip()
        
        # Pisahkan emoji jika ada
        if "_" in rest:
            parts = rest.split("_", 1)
            if len(parts[0]) <= 3 and not parts[0].isalnum() and parts[0].strip():
                icon = parts[0]
                title = parts[1].replace("_", " ").strip()
        
        # FALLBACK: jika title kosong, gunakan nama file tanpa nomor
        if not title or title.strip(" _") == "":
            title = p.replace(".py", "").lstrip("0123456789_").strip("_ ").strip() or "Untitled"
        
        page_list.append(st.Page(f"{PAGES_DIR}/{p}", title=title, icon=icon))
    else:
        page_list.append(st.Page(f"{PAGES_DIR}/{p}"))

pg = st.navigation(page_list)
pg.run()
