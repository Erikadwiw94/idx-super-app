import streamlit as st
import subprocess
import os

HERMES_PATH = "/home/server/hermes-agent"
# PENTING: pakai Python dari venv Hermes (3.14), bukan venv Streamlit (3.11)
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

st.set_page_config(page_title="Hermes Agent Chat", layout="wide")
st.title("🤖 Hermes Agent Chat")
st.markdown("Antarmuka chat untuk Hermes Agent (via subprocess CLI).")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Tanyakan sesuatu ke Hermes..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Hermes sedang berpikir..."):
            try:
                result = subprocess.run(
                    [HERMES_PY, "-m", "hermes_cli.main", "-z", prompt],
                    cwd=HERMES_PATH,
                    capture_output=True,
                    text=True,
                    timeout=180,
                    env=load_hermes_env()
                )
                response = result.stdout.strip()
                if not response and result.stderr:
                    response = f"⚠️ Error: {result.stderr.strip()[:800]}"
                elif not response:
                    response = "⚠️ Tidak ada respons dari Hermes."
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except subprocess.TimeoutExpired:
                st.error("⏱️ Timeout 3 menit. Coba prompt lebih pendek.")
            except Exception as e:
                st.error(f"Error: {e}")
