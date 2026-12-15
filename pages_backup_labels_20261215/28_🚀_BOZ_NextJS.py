import streamlit as st

st.set_page_config(layout="wide", page_title="BOZ NextJS", page_icon="🚀")

# Suntikkan CSS untuk menghilangkan padding Streamlit dan membuat iframe full screen
st.markdown("""
    <style>
        /* Menghilangkan padding default Streamlit */
        .block-container {
            padding-top: 0rem !important;
            padding-bottom: 0rem !important;
            padding-left: 0rem !important;
            padding-right: 0rem !important;
            max-width: 100% !important;
        }
        
        /* Menyembunyikan header, menu, dan footer Streamlit */
        header {visibility: hidden;}
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        
        /* Memaksa iframe mengisi 100% tinggi layar browser */
        iframe {
            height: 100vh !important; 
            width: 100% !important;
            border: none;
            display: block;
        }
    </style>
""", unsafe_allow_html=True)

# URL BOZ Anda
BOZ_URL = "http://localhost:21526"

# Tampilkan BOZ menggunakan tag iframe HTML murni
st.markdown(f'<iframe src="{BOZ_URL}"></iframe>', unsafe_allow_html=True)
