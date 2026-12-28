import hmac
import streamlit as st

def check():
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