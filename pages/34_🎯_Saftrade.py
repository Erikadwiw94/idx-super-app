import streamlit as st
import os
import time
import subprocess
import pandas as pd
import ast

st.set_page_config(page_title="Saftrade Bot", page_icon="🎯", layout="wide")

st.title("🎯 Saftrade - AI Trading Bot")
st.write("Monitor sinyal trading dan log aktivitas bot di latar belakang.")
st.divider()

LOG_FILE = "/home/server/Saftrade/app.log"
SAFTRADE_DIR = "/home/server/Saftrade"
SIGNALS_FILE = "/home/server/Saftrade/signals.csv"

# --- TOMBOL KONTROL ---
col1, col2, col3 = st.columns(3)
with col1:
    if st.button("▶️ Jalankan Bot (Manual)", type="primary"):
        try:
            subprocess.Popen(
                ["nohup", "venv/bin/python", "main.py"],
                cwd=SAFTRADE_DIR,
                stdout=open(LOG_FILE, "a"),
                stderr=subprocess.STDOUT,
                preexec_fn=os.setpgrp
            )
            st.success("Bot berhasil dijalankan di background!")
        except Exception as e:
            st.error(f"Gagal menjalankan bot: {e}")

with col2:
    if st.button("🗑️ Bersihkan Log"):
        try:
            open(LOG_FILE, "w").close()
            st.success("Log berhasil dibersihkan.")
        except Exception as e:
            st.error(f"Gagal membersihkan log: {e}")

with col3:
    auto_refresh = st.checkbox("Auto-Refresh Log (5 detik)", value=False)

st.divider()

# --- TABEL SINYAL (DIPERBAIKI) ---
st.subheader("📊 Hasil Sinyal Trading (signals.csv)")
if os.path.exists(SIGNALS_FILE):
    try:
        df = pd.read_csv(SIGNALS_FILE)
        
        # Fungsi untuk merapikan JSON di signal_type
        def parse_signal(sig_str):
            try:
                sig_dict = ast.literal_eval(sig_str)
                active_signals = [k.replace('_', ' ').title() for k, v in sig_dict.items() if v is True]
                return ", ".join(active_signals) if active_signals else "No Signal"
            except:
                return sig_str

        if 'signal_type' in df.columns:
            df['signal_type'] = df['signal_type'].apply(parse_signal)
            
        # Rename kolom agar lebih rapi
        df = df.rename(columns={
            'date': 'Tanggal',
            'ticker': 'Saham',
            'close': 'Harga',
            'signal_type': 'Sinyal',
            'ai_valid': 'Validasi AI',
            'entry': 'Entry',
            'sl': 'Stop Loss',
            'tp': 'Take Profit'
        })
        
        st.dataframe(df, width="stretch", hide_index=True)
    except Exception as e:
        st.warning(f"Gagal membaca file signals.csv: {e}")
else:
    st.info("Belum ada sinyal yang tercatat di signals.csv.")
    
st.divider()

# --- LOG AKTIVITAS ---
st.subheader("📜 Log Aktivitas Bot")
if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        log_content = f.read()
    
    lines = log_content.strip().split('\n')
    display_log = '\n'.join(lines[-50:]) if len(lines) > 50 else log_content
    
    if display_log.strip():
        st.code(display_log, language="log")
    else:
        st.info("Log masih kosong.")
else:
    st.warning(f"File log belum dibuat di {LOG_FILE}.")

if auto_refresh:
    time.sleep(5)
    st.rerun()
