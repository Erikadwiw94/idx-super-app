import streamlit as st
import requests
import pandas as pd

st.set_page_config(page_title="Bursarium API Explorer", layout="wide")
st.title("🏦 Bursarium - IDX Edge API Explorer")
st.markdown("""
**IDX data at the edge.** Menarik data langsung dari API Bursarium (Cloudflare Workers).
*Catatan: Jika ingin menjalankan server sendiri (localhost), ubah URL di bawah.*
""")

# Sidebar untuk konfigurasi API
with st.sidebar:
    st.header("⚙️ Pengaturan API")
    # Default ke instance publik, tapi user bisa ganti ke localhost:8787 jika menjalankan wrangler dev
    api_base_url = st.text_input("Bursarium API URL:", value="https://bursarium.sarbeh.com")
    st.info("Gunakan URL publik atau `http://localhost:8787` jika Anda menjalankan server lokal.")

tab1, tab2, tab3 = st.tabs(["🏢 Companies", "📈 Market Indices", "🌍 KSEI Ownership"])

with tab1:
    st.subheader("Daftar Perusahaan (Companies)")
    if st.button("Tarik Data Perusahaan", key="btn_companies"):
        with st.spinner("Menarik data dari Bursarium..."):
            try:
                response = requests.get(f"{api_base_url}/companies", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    # Ekstrak data dari struktur JSON standar { "data": [...] }
                    if "data" in data and data["data"]:
                        df = pd.DataFrame(data["data"])
                        st.dataframe(df, use_container_width=True)
                        st.success(f"Berhasil menarik {len(df)} data perusahaan.")
                    else:
                        st.warning("Data kosong atau format tidak dikenali.")
                        st.json(data)
                else:
                    st.error(f"Gagal: HTTP {response.status_code} - {response.text}")
            except Exception as e:
                st.error(f"Error: {e}")

with tab2:
    st.subheader("Indeks Pasar (IHSG, LQ45, dll)")
    if st.button("Tarik Data Indeks", key="btn_indices"):
        with st.spinner("Menarik data indeks..."):
            try:
                response = requests.get(f"{api_base_url}/market/indices", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if "data" in data and data["data"]:
                        df = pd.DataFrame(data["data"])
                        st.dataframe(df, use_container_width=True)
                    else:
                        st.warning("Data kosong atau format tidak dikenali.")
                        st.json(data)
                else:
                    st.error(f"Gagal: HTTP {response.status_code}")
            except Exception as e:
                st.error(f"Error: {e}")

with tab3:
    st.subheader("KSEI Ownership Intelligence (Saham Asing)")
    st.write("Menampilkan 10 saham dengan kepemilikan asing tertinggi.")
    if st.button("Tarik Data KSEI", key="btn_ksei"):
        with st.spinner("Menarik data KSEI..."):
            try:
                response = requests.get(f"{api_base_url}/ksei/top-foreign-owned?limit=10", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if "data" in data and data["data"]:
                        df = pd.DataFrame(data["data"])
                        st.dataframe(df, use_container_width=True)
                    else:
                        st.warning("Data kosong atau format tidak dikenali.")
                        st.json(data)
                else:
                    st.error(f"Gagal: HTTP {response.status_code}")
            except Exception as e:
                st.error(f"Error: {e}")

st.divider()
st.markdown("""
**💡 Info Tambahan:**
Bursarium adalah proyek open source yang dideploy di Cloudflare Workers. 
Jika kamu ingin menjalankannya secara lokal, kamu harus memiliki akun Cloudflare dan menggunakan perintah `npx wrangler dev` di folder proyek.
""")
