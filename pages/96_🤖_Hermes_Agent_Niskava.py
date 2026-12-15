import streamlit as st
import subprocess
import os

st.set_page_config(
    page_title="Hermes Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# === CUSTOM CSS (tema Niskava) ===
st.markdown("""
<style>
    .stApp { background-color: #0a0a0a; }
    [data-testid="stSidebar"] {
        background-color: #0f0f0f;
        border-right: 1px solid #1f1f1f;
    }
    #MainMenu, footer, header {visibility: hidden;}
    
    [data-testid="stChatMessage"] {
        background-color: #141414;
        border: 1px solid #1f1f1f;
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    
    [data-testid="stChatInput"] textarea {
        background-color: #1a1a1a !important;
        border: 1px solid #2a2a2a !important;
        border-radius: 12px !important;
        color: #e5e5e5 !important;
    }
    
    .stButton > button {
        background-color: #1a1a1a;
        color: #e5e5e5;
        border: 1px solid #2a2a2a;
        border-radius: 10px;
        text-align: left;
        padding: 1rem;
        width: 100%;
        transition: all 0.2s;
        height: auto;
        white-space: pre-wrap;
    }
    .stButton > button:hover {
        background-color: #242424;
        border-color: #3a3a3a;
    }
    .stButton > button[kind="primary"] {
        background-color: #ffffff;
        color: #000000;
        font-weight: 600;
        border: none;
        text-align: center;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #e5e5e5;
    }
    
    .hero-title {
        color: #ffffff;
        font-size: 2.5rem;
        font-weight: 700;
        line-height: 1.2;
        text-align: center;
        margin: 1rem 0;
    }
    .hero-subtitle {
        color: #888888;
        font-size: 1rem;
        text-align: center;
        margin-bottom: 2rem;
    }
    .badge {
        background-color: #1a1a1a;
        border: 1px solid #2a2a2a;
        border-radius: 20px;
        padding: 0.3rem 1rem;
        color: #e5e5e5;
        font-size: 0.85rem;
        display: inline-block;
    }
    .menu-item {
        color: #e5e5e5;
        padding: 0.6rem 0.8rem;
        border-radius: 8px;
        margin: 0.2rem 0;
        font-size: 0.9rem;
    }
    .menu-item:hover { background-color: #1a1a1a; }
</style>
""", unsafe_allow_html=True)

# === HERMES CONFIG ===
HERMES_PATH = "/home/server/hermes-agent"
HERMES_PY = f"{HERMES_PATH}/.venv/bin/python"

def load_hermes_env():
    env = os.environ.copy()
    env_file = f"{HERMES_PATH}/.env"
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
    return env

def ask_hermes(prompt, timeout=180):
    try:
        result = subprocess.run(
            [HERMES_PY, "-m", "hermes_cli.main", "-z", prompt, "--yolo"],
            cwd=HERMES_PATH,
            capture_output=True, text=True, timeout=timeout,
            env=load_hermes_env()
        )
        out = (result.stdout or "").strip()
        err = (result.stderr or "").strip()
        if out:
            return out, None
        # Deteksi error 402 (billing)
        if "402" in err or "Insufficient credits" in err:
            return None, "💳 **Kredit habis.** Model yang dipakai berbayar. Ganti ke model `:free` di `~/.hermes/config.yaml`."
        return None, err or "Tidak ada respons dari Hermes."
    except subprocess.TimeoutExpired:
        return None, f"⏱️ Timeout {timeout}s. Model mungkin lambat atau server sibuk."
    except Exception as e:
        return None, f"Error: {e}"

# === SESSION STATE ===
if "hermes_messages" not in st.session_state:
    st.session_state.hermes_messages = []
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# === SIDEBAR ===
with st.sidebar:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 0.8rem; padding: 0.5rem 0 1.5rem 0;">
        <div style="width: 42px; height: 42px; background: linear-gradient(135deg, #ff6b6b, #ffa500); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 1.5rem;">🤖</div>
        <div>
            <div style="color: #ffffff; font-weight: 700; font-size: 1rem;">HERMES</div>
            <div style="color: #888888; font-size: 0.7rem;">AI for smarter analysis</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    if st.button("+  Chat Baru", type="primary", use_container_width=True):
        st.session_state.hermes_messages = []
        st.rerun()
    
    st.markdown('<div style="color: #888888; font-size: 0.7rem; font-weight: 600; margin: 1rem 0 0.5rem 0.8rem;">MENU</div>', unsafe_allow_html=True)
    st.markdown('<div class="menu-item">💬 Percakapan AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="menu-item">📊 Analisis Pasar</div>', unsafe_allow_html=True)
    st.markdown('<div class="menu-item">🧠 Memory Graph</div>', unsafe_allow_html=True)
    st.markdown('<div class="menu-item">📚 Panduan</div>', unsafe_allow_html=True)
    
    st.markdown('<div style="color: #888888; font-size: 0.7rem; font-weight: 600; margin: 1rem 0 0.5rem 0.8rem;">RIWAYAT</div>', unsafe_allow_html=True)
    if st.session_state.hermes_messages:
        user_msgs = [m for m in st.session_state.hermes_messages if m["role"] == "user"]
        for msg in user_msgs[-5:]:
            preview = msg["content"][:35] + ("…" if len(msg["content"]) > 35 else "")
            st.markdown(f'<div style="color: #888888; font-size: 0.75rem; padding: 0.3rem 0.8rem;">• {preview}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div style="color: #555; font-size: 0.75rem; font-style: italic; padding: 0 0.8rem;">Belum ada riwayat.</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    st.markdown('<div style="color: #888; font-size: 0.75rem;">👤 User · v1.0</div>', unsafe_allow_html=True)

# === MAIN AREA ===
col_l, col_r = st.columns([6, 1])
with col_l:
    st.markdown('<div style="color: #e5e5e5; font-size: 1rem; padding: 0.5rem 0;">Percakapan AI</div>', unsafe_allow_html=True)
with col_r:
    st.markdown('<div style="text-align: right;"><span class="badge">🟢 Online</span></div>', unsafe_allow_html=True)

st.markdown('<hr style="border-color: #1f1f1f; margin: 0.5rem 0;">', unsafe_allow_html=True)

# Hero (hanya jika belum ada chat)
if not st.session_state.hermes_messages:
    st.markdown("""
    <div style="text-align: center; padding: 2rem 0 1rem 0;">
        <div style="width: 80px; height: 80px; background: linear-gradient(135deg, #ff6b6b, #ffa500); border-radius: 20px; display: inline-flex; align-items: center; justify-content: center; font-size: 2.5rem; margin-bottom: 1rem;">🤖</div>
        <div style="margin-bottom: 1.5rem;"><span class="badge">HERMES AI</span></div>
        <h1 class="hero-title">Analisis lebih dalam<br>dengan AI yang lebih cerdas.</h1>
        <p class="hero-subtitle">Tanyakan apa pun tentang pasar, saham, atau strategi investasi. Hermes akan menganalisis data dan memberikan insight.</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown('<div style="color: #888; font-size: 0.85rem; margin-bottom: 1rem; text-align: center;">Pilih topik untuk memulai:</div>', unsafe_allow_html=True)
    
    quick_actions = [
        ("📈", "Analisis Saham", "Analisis teknikal & fundamental BBCA"),
        ("📰", "Berita Pasar", "Ringkasan berita saham terbaru hari ini"),
        ("💰", "Valuasi DCF", "Hitung harga wajar BBCA dengan DCF"),
        ("🕵️", "Bandarmology", "Broker mana yang akumulasi BBRI?"),
        ("📊", "Analisis Sektor", "Analisis sektor perbankan Indonesia"),
        ("🧠", "Strategi Trading", "Strategi swing trading 1 minggu"),
    ]
    
    for row_start in range(0, len(quick_actions), 3):
        cols = st.columns(3)
        for i, col in enumerate(cols):
            if row_start + i < len(quick_actions):
                icon, title, subtitle = quick_actions[row_start + i]
                with col:
                    if st.button(f"{icon}  **{title}**\n\n_{subtitle}_", key=f"qa_{row_start+i}", use_container_width=True):
                        st.session_state.pending_prompt = subtitle
                        st.rerun()

# Chat history
for message in st.session_state.hermes_messages:
    avatar = "🧑" if message["role"] == "user" else "🤖"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

# Handle pending prompt (dari quick action)
if st.session_state.pending_prompt:
    prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None
    st.session_state.hermes_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Hermes menganalisis..."):
            response, err = ask_hermes(prompt)
            if response:
                st.markdown(response)
                st.session_state.hermes_messages.append({"role": "assistant", "content": response})
            else:
                st.error(f"⚠️ {err}")
    st.rerun()

# Chat input
if prompt := st.chat_input("Tanya Hermes tentang saham, emiten, berita, atau strategi..."):
    st.session_state.hermes_messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Hermes berpikir..."):
            response, err = ask_hermes(prompt)
            if response:
                st.markdown(response)
                st.session_state.hermes_messages.append({"role": "assistant", "content": response})
            else:
                st.error(f"⚠️ {err}")

# Footer
st.markdown("""
<div style="text-align: center; color: #555; font-size: 0.7rem; padding: 2rem 0 1rem 0; border-top: 1px solid #1f1f1f; margin-top: 2rem;">
    Riset intelijen pasar modal berbasis bukti • Bukan rekomendasi transaksi finansial
</div>
""", unsafe_allow_html=True)
