import base64
import hmac
from pathlib import Path
import requests
import streamlit as st

class ShopSession(requests.Session):
    """Reuses the database connection and blocks changes in demo mode."""
    def request(self, method, url, *args, **kwargs):
        if st.session_state.get("demo") and method.upper() != "GET":
            blocked = requests.Response()
            blocked.status_code = 403
            blocked._content = b'{"message": "Demo mode: saving is turned off."}'
            return blocked
        return super().request(method, url, *args, **kwargs)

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

def login_page():
    # hide the menu and show a small centred card until the user logs in
    st.html("""<style>
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
    [data-testid="stExpandSidebarButton"] { display: none; }
    [data-testid="stMainBlockContainer"] { max-width: 460px; margin-top: 12vh; }
    </style>""")
    st.title("Smart Shop")
    st.caption("Sign in to continue")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        sent = st.form_submit_button("Log in", type="primary", width="stretch")
    if sent:
        real_user = st.secrets.get("APP_USER", "")
        real_password = st.secrets.get("APP_PASSWORD", "")
        user_ok = hmac.compare_digest(username.strip().encode(), real_user.encode())
        password_ok = hmac.compare_digest(password.encode(), real_password.encode())
        if real_user and real_password and user_ok and password_ok:
            st.session_state.logged_in = True
            st.rerun()
        st.error("Wrong username or password")
    if "auth" in st.secrets:
        st.button("Continue with Google", on_click=st.login, width="stretch")
    st.caption("Just looking? No password needed.")
    if st.button("Try demo (view only)", width="stretch"):
        st.session_state.logged_in = True
        st.session_state.demo = True
        st.rerun()

def check():
    st.session_state.setdefault("http", ShopSession())
    glass()
    google = getattr(st.user, "is_logged_in", False)
    if google:
        # anyone can sign in with Google, so only listed emails may make changes
        owners = [e.lower() for e in st.secrets.get("ALLOWED_EMAILS", [])]
        email = str(st.user.get("email", "")).lower()
        verified = st.user.get("email_verified") is True
        st.session_state.logged_in = True
        st.session_state.demo = not (verified and email in owners)
    if not st.session_state.get("logged_in"):
        login_page()
        st.stop()
    if st.session_state.get("demo"):
        st.sidebar.info("Demo mode: you can look around, but changes are not saved.")
    if st.sidebar.button("Log out"):
        st.session_state.clear()
        if google:
            st.logout()
        else:
            st.rerun()
