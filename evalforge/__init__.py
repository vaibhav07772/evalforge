import os
from dotenv import load_dotenv

load_dotenv()

# Cloud compatibility: Streamlit Secrets -> env vars
try:
    import streamlit as st
    for k, v in st.secrets.items():
        os.environ.setdefault(str(k), str(v))
except Exception:
    pass