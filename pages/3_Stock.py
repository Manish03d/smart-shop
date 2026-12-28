import datetime
import requests
import streamlit as st

st.set_page_config(page_title="Stock", layout="wide")
import auth
auth.check()
URL = st.secrets["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
HEAD = {"apikey": st.secrets["SUPABASE_KEY"]}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
today = datetime.datetime.now(IST).date()

def api(method, path, **kwargs):
    r = st.session_state.http.request(method, URL + path, headers=HEAD, timeout=20, **kwargs)
    if not r.ok:
        st.error(r.text)
        st.stop()
    return r.json() if r.text else []

st.title("Stock")
if "done" in st.session_state:
    st.success(st.session_state.pop("done"))
products = {p["id"]: p for p in api("GET", "products?select=*&order=name")}
if not products:
    st.info("Add a product first.")
    st.stop()

st.subheader("Receive goods")
pid = st.selectbox("Product", list(products), format_func=lambda i: products[i]["name"])
with st.form(f"receive_{pid}", clear_on_submit=True):
    qty = st.number_input("Quantity", min_value=1, step=1)
    cost = st.number_input("Cost price per unit", min_value=0.0,
                           value=float(products[pid]["cost_price"] or 0))
    expiry = st.date_input("Expiry date (leave empty if none)", value=None,
                           format="DD/MM/YYYY")
    if st.form_submit_button("Add stock"):
        if expiry and expiry < today:
            st.warning("This expiry date has already passed.")
        else:
            api("POST", "stock_batches", json={
                "product_id": pid, "quantity": qty, "cost_price": cost,
                "expiry_date": expiry.isoformat() if expiry else None})
            st.session_state.done = f"Added {qty} × {products[pid]['name']}"
            st.rerun()

st.subheader("Current stock")
batches = api("GET", "stock_batches?select=product_id,quantity,expiry_date&quantity=gt.0")
soon = (today + datetime.timedelta(days=7)).isoformat()
rows = []
for i, p in products.items():
    mine = [b for b in batches if b["product_id"] == i]
    good = [b for b in mine
            if not b["expiry_date"] or b["expiry_date"] >= today.isoformat()]
    usable = sum(b["quantity"] for b in good)
    rows.append({
        "Product": p["name"],
        "Usable": usable,
        "Expiring in 7 days": sum(b["quantity"] for b in good
                                  if b["expiry_date"] and b["expiry_date"] <= soon),
        "Expired": sum(b["quantity"] for b in mine) - usable,
        "Status": "Low" if usable <= 5 else "OK"})
st.dataframe(rows, hide_index=True)