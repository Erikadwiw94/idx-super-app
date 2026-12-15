import streamlit as st
import subprocess

st.set_page_config(page_title="Friday Screener", layout="wide")
st.title("📅 Friday Screener - Fundamental Analysis")
st.markdown("Aplikasi CLI yang di-wrap ke dalam antarmuka web. Masukkan kode saham untuk melihat skor fundamentalnya.")

# Form Input
col1, col2 = st.columns([1, 2])
with col1:
    ticker = st.text_input("Masukkan Ticker (contoh: BBCA, TLKM, BMRI):", value="BBCA").upper()
with col2:
    st.write("")
    st.write("")
    include_news = st.checkbox("Sertakan Analisis Berita", value=False)

if st.button("🔍 Screen Saham", type="primary"):
    if ticker:
        with st.spinner(f"Menganalisis fundamental {ticker}... (Mohon tunggu)"):
            
            # Path ke python virtual env milik friday-screener
            python_exe = "/home/server/friday-screener/venv/bin/python"
            
            # Susun perintah CLI
            cmd = [python_exe, "-m", "src.main", "screen", ticker, "--detailed"]
            if not include_news:
                cmd.append("--no-news")
            
            # Jalankan perintah dan tangkap outputnya
            try:
                result = subprocess.run(
                    cmd, 
                    cwd="/home/server/friday-screener", 
                    capture_output=True, 
                    text=True, 
                    timeout=60 # Maksimal 60 detik
                )
                
                # Tampilkan hasil
                if result.returncode == 0:
                    st.success(f"Analisis untuk {ticker} selesai!")
                    # Tampilkan output terminal di Streamlit
                    st.code(result.stdout, language="text")
                else:
                    st.error("Terjadi kesalahan saat menjalankan screener:")
                    st.code(result.stderr, language="text")
                    
            except subprocess.TimeoutExpired:
                st.error("Waktu habis! Koneksi ke Yahoo Finance mungkin lambat. Coba lagi.")
            except Exception as e:
                st.error(f"Error: {e}")
