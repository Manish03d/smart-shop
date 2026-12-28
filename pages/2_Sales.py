import datetime
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Daily sales", layout="wide")
import auth
auth.check()
URL = st.secrets["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
HEAD = {"apikey": st.secrets["SUPABASE_KEY"]}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

st.title("Daily sales")
day = st.date_input("Date", datetime.datetime.now(IST).date(), format="DD/MM/YYYY")
start = datetime.datetime.combine(day, datetime.time(), IST)
end = start + datetime.timedelta(days=1)

r = st.session_state.http.get(URL + "bills", headers=HEAD, timeout=20, params=[
    ("select", "id,created_at,payment_type,total"),
    ("created_at", f"gte.{start.isoformat()}"),
    ("created_at", f"lt.{end.isoformat()}"),
    ("cancelled_at", "is.null"),
    ("order", "id"),
])
if not r.ok:
    st.error(r.text)
    st.stop()
bills = r.json()

cash = sum(b["total"] for b in bills if b["payment_type"] == "cash")
upi = sum(b["total"] for b in bills if b["payment_type"] == "upi")

a, b, c, d = st.columns(4)
a.metric("Total sales", f"₹{cash + upi:.2f}")
b.metric("Cash", f"₹{cash:.2f}")
c.metric("UPI", f"₹{upi:.2f}")
d.metric("Bills", len(bills))

if bills:
    st.dataframe(
        [{"Bill": x["id"],
          "Time": pd.to_datetime(x["created_at"]).tz_convert("Asia/Kolkata").strftime("%I:%M %p"),
          "Payment": x["payment_type"].upper(),
          "Total (₹)": x["total"]} for x in bills],
        hide_index=True)
else:
    st.info("No bills on this date.")
if bills:
    st.subheader("Cancel a bill")
    totals = {x["id"]: x["total"] for x in bills}
    pick = st.selectbox("Bill number", list(totals), index=None,
                        format_func=lambda i: f"Bill {i} - ₹{totals[i]}")
    sure = st.checkbox("Money refunded and goods returned", key=f"sure_{pick}")
    if st.button("Cancel bill", disabled=not (pick and sure)):
        r = st.session_state.http.post(URL + "rpc/cancel_bill", headers=HEAD,
                          json={"p_bill": pick}, timeout=20)
        if r.ok:
            st.rerun()
        else:
            st.error(r.json().get("message", r.text))