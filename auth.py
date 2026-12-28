import base64
import hmac
from pathlib import Path
import streamlit as st

def glass():
    photo = Path(__file__).with_name("background.jpg")
    if photo.exists():
        data = base64.b64encode(photo.read_bytes()).decode()
        background = f'url("data:image/jpeg;base64,{data}")'
    else:
        background = "linear-gradient(135deg, #14532d, #3f6212, #052e16)"
    st.html(f"""<style>
    .stApp {{ background: {background} center / cover fixed; }}
    [data-testid="stHeader"] {{ background: transparent; }}
    [data-testid="stMainBlockContainer"], [data-testid="stSidebar"] {{
        background: rgba(20, 45, 30, 0.45);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        border: 1px solid rgba(255, 255, 255, 0.25);
    }}
    [data-testid="stMainBlockContainer"] {{
        border-radius: 24px;
        margin-top: 4rem;
        margin-bottom: 2rem;
        padding: 2rem;
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.35);
    }}
    [data-testid="stForm"], [data-testid="stMetric"] {{
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.25);
        border-radius: 16px;
        padding: 16px;
    }}
    .stButton button, .stFormSubmitButton button {{ border-radius: 12px; }}
    </style>""")

def check():
    glass()
    if st.session_state.get("logged_in"):
        return
    st.title("Shop login")
    with st.form("login"):
        password = st.text_input("Password", type="password")
        sent = st.form_submit_button("Log in")
    if sent:
        real = st.secrets.get("APP_PASSWORD", "")
        if real and hmac.compare_digest(password.encode(), real.encode()):
            st.session_state.logged_in = True
            st.rerun()
        st.error("Wrong password")
    st.stop()
