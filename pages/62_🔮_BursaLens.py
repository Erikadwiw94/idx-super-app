import streamlit as st

st.set_page_config(page_title="BursaLens - LSTM Prediction", layout="wide")
st.title("🔮 BursaLens - AI Stock Prediction")
st.markdown("Aplikasi Next.js + TensorFlow. Jika layar kosong, pastikan Frontend (port 3050) dan Backend (port 5000) sudah berjalan.")

# Panggil Frontend Next.js
st.components.v1.iframe("/bursalens/", height=950, scrolling=True)
