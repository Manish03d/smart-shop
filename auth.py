import hmac
import streamlit as st

GLASS = """
<style>
.stApp {
    background: linear-gradient(135deg, #0f172a, #4c1d95 50%, #0e7490);
    background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"], [data-testid="stForm"], [data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.08);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.18);
}
[data-testid="stForm"], [data-testid="stMetric"] {
    border-radius: 18px;
    padding: 16px;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}
.stButton button, .stFormSubmitButton button, .stLinkButton a {
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.3);
}
</style>
"""

def check():
    st.html(GLASS)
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