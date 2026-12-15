import streamlit as st
st.set_page_config(layout="wide", page_title="Quant Research", page_icon="🧮")
st.markdown("""
    <style>
        .block-container { padding: 0 !important; max-width: 100% !important; }
        header {visibility: hidden;} #MainMenu {visibility: hidden;} footer {visibility: hidden;}
        iframe { height: 100vh !important; width: 100% !important; border: none; display: block; }
    </style>
""", unsafe_allow_html=True)
st.markdown('<iframe src="http://localhost:8507"></iframe>', unsafe_allow_html=True)
