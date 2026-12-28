import datetime
from urllib.parse import quote
import requests
import streamlit as st

st.set_page_config(page_title="Orders", layout="wide")
import auth
auth.check()
URL = st.secrets["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
HEAD = {"apikey": st.secrets["SUPABASE_KEY"]}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
today = datetime.datetime.now(IST).date().isoformat()

def api(method, path, **kwargs):
    r = st.session_state.http.request(method, URL + path, headers=HEAD, timeout=20, **kwargs)
    if not r.ok:
        st.error(r.text)
        st.stop()
    return r.json() if r.text else []

st.title("Orders")
products = api("GET", "products?select=*&order=name")
suppliers = api("GET", "suppliers?select=id,name,phone&order=name")

stock = {}
for b in api("GET", "stock_batches?select=product_id,quantity,expiry_date&quantity=gt.0"):
    if not b["expiry_date"] or b["expiry_date"] >= today:
        stock[b["product_id"]] = stock.get(b["product_id"], 0) + b["quantity"]

low = [p for p in products if stock.get(p["id"], 0) <= p["reorder_level"]]
if not low:
    st.success("Nothing needs ordering.")

for s in suppliers:
    items = [p for p in low if p["supplier_id"] == s["id"]]
    st.subheader(s["name"])
    phone = st.text_input("WhatsApp number", s["phone"] or "", key=f"phone_{s['id']}")
    if st.button("Save number", key=f"save_{s['id']}"):
        api("PATCH", f"suppliers?id=eq.{s['id']}", json={"phone": phone.strip()})
        st.rerun()
    if not items:
        st.caption("No low-stock items.")
        continue
    rows = st.data_editor(
        [{"Product": p["name"], "In stock": stock.get(p["id"], 0),
          "Order": int(max(2 * p["reorder_level"] - stock.get(p["id"], 0), 0))}
         for p in items],
        hide_index=True, disabled=["Product", "In stock"], key=f"order_{s['id']}")
    lines = [f"{x['Product']}: {x['Order']}" for x in rows if x["Order"] and x["Order"] > 0]
    digits = "".join(ch for ch in phone if ch.isdigit())
    if len(digits) == 10:
        digits = "91" + digits
    if lines and len(digits) >= 12:
        message = "Order from Pandian Stores:\n" + "\n".join(lines)
        st.link_button("Send on WhatsApp", f"https://wa.me/{digits}?text={quote(message)}")
    else:
        st.caption("Enter a valid number and at least one quantity.")

missing = [p["name"] for p in low if not p["supplier_id"]]
if missing:
    st.warning("Low stock with no supplier: " + ", ".join(missing))