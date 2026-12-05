import streamlit as st
import streamlit.components.v1 as components
import requests

# URL ke API Quantist (sesuaikan port dengan yang kamu jalankan di Tahap 2)
API_URL = "http://192.168.161.1:8080"

st.set_page_config(page_title="Quantist API Explorer", layout="wide")
st.title("📊 Quantist API - Institutional Backend")
st.markdown("""
Backend API canggih untuk analisis saham tingkat institusi (Volume Profile, Money Flow, Web Chart Contract).
*Catatan: API ini berjalan secara lokal dan dilindungi oleh Copyright Quantist.io.*
""")

tab1, tab2 = st.tabs(["🛠️ Swagger UI (Dokumentasi API)", "🟢 Cek Status API"])

with tab1:
    st.subheader("FastAPI Swagger UI")
    st.write("Gunakan antarmuka di bawah ini untuk menguji endpoint API secara langsung (GET/POST).")
    
    # FastAPI otomatis menyediakan Swagger UI di route /docs
    swagger_url = f"{API_URL}/docs"
    
    # Kita tampilkan Swagger UI di dalam iframe
    st.components.v1.iframe(swagger_url, height=800, scrolling=True)
    
    st.info(f"Jika layar kosong, pastikan API sudah berjalan di `{API_URL}`.")

with tab2:
    st.subheader("API Health Check")
    if st.button("Cek Koneksi ke API"):
        try:
            # Coba akses root endpoint (biasanya menampilkan {"message": "Welcome"} atau sejenisnya)
            response = requests.get(API_URL, timeout=5)
            if response.status_code == 200:
                st.success(f"✅ API Terhubung! Status: {response.status_code}")
                st.json(response.json())
            else:
                st.warning(f"⚠️ API merespons dengan status: {response.status_code}")
                st.text(response.text)
        except requests.exceptions.ConnectionError:
            st.error(f"❌ Gagal terhubung ke API di {API_URL}. Pastikan server uvicorn sudah berjalan.")
        except Exception as e:
            st.error(f"Error: {e}")
