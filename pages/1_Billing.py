import io, html, datetime
from urllib.parse import urlencode, quote
import qrcode, requests
import streamlit as st

st.set_page_config(page_title="Billing", layout="wide")
import auth
auth.check()
URL = st.secrets["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
HEAD = {"apikey": st.secrets["SUPABASE_KEY"]}
ss = st.session_state
ss.setdefault("cart", {})

def api(method, path, **kwargs):
    r = st.session_state.http.request(method, URL + path, headers=HEAD, timeout=20, **kwargs)
    if not r.ok:
        st.error(r.json().get("message", r.text))
        st.stop()
    return r.json() if r.text else None

products = {p["id"]: p for p in api("GET", "products?select=*&order=name")}
today = str(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date())
stock = {}
for b in api("GET", "stock_batches?select=product_id,quantity,expiry_date"):
    if not b["expiry_date"] or b["expiry_date"] >= today:
        stock[b["product_id"]] = stock.get(b["product_id"], 0) + b["quantity"]

def add(pid):
    if ss.cart.get(pid, 0) + 1 > stock.get(pid, 0):
        ss.msg = f"Not enough stock for {products[pid]['name']}"
    else:
        ss.cart[pid] = ss.cart.get(pid, 0) + 1

def less(pid):
    ss.cart[pid] -= 1
    if ss.cart[pid] <= 0:
        del ss.cart[pid]

def scanned():
    code = ss.scan.strip()
    found = [i for i, p in products.items() if p["code"] == code]
    if found:
        add(found[0])
    elif code:
        ss.msg = f"No product with code {code}"
    ss.scan = ""

def picked():
    if ss.pick is not None:
        add(ss.pick)
        ss.pick = None

def total():
    return sum(products[i]["selling_price"] * q for i, q in ss.cart.items())

def save(payment):
    items = [{"product_id": i, "quantity": q} for i, q in ss.cart.items()]
    lines = [(products[i]["name"], q, products[i]["selling_price"] * q) for i, q in ss.cart.items()]
    amount = total()
    bill = api("POST", "rpc/save_bill", json={"p_payment": payment, "p_items": items})
    ss.receipt = (bill, payment, lines, amount)
    ss.cart, ss.paying = {}, False
    st.rerun()

# 1. Receipt
if "receipt" in ss:
    bill, payment, lines, amount = ss.receipt
    rows = "".join(f"<tr><td>{html.escape(n)} x {q}</td><td align=right>₹{a:.2f}</td></tr>"
                   for n, q, a in lines)
    st.iframe(f"""<div style="background:#fff;color:#000;font-family:monospace;max-width:320px;padding:16px">
    <h3>Pandian Stores</h3>Bill {bill} · {today} · {payment.upper()}<hr>
    <table width=100%>{rows}</table><hr><h3>Total ₹{amount:.2f}</h3>Thank you!<br><br>
    <button onclick="this.style.display='none';window.print();this.style.display=''">Print bill</button></div>""",
              height=450)
    if st.button("New bill", type="primary"):
        del ss.receipt
        st.rerun()
    st.stop()

# 2. UPI payment
if ss.get("paying"):
    amount = total()
    st.title(f"Scan to pay ₹{amount:.2f}")
    upi = st.secrets.get("UPI_ID")
    if not upi:
        st.warning('Add UPI_ID = "yourid@bank" to secrets.toml')
    else:
        link = "upi://pay?" + urlencode(
            {"pa": upi, "pn": "Pandian Stores", "am": f"{amount:.2f}", "cu": "INR"},
            quote_via=quote, safe="@")
        img = io.BytesIO()
        qrcode.make(link).save(img)
        st.image(img.getvalue(), width=300)
        st.info("Check that the money arrived in your account before confirming.")
        if st.button("Payment received", type="primary"):
            save("upi")
    if st.button("Cancel"):
        ss.paying = False
        st.rerun()
    st.stop()

# 3. Billing
st.title("New bill")
left, right = st.columns([3, 1])
with left:
    st.text_input("Scan QR / barcode (click here, then scan)", key="scan", on_change=scanned)
    st.selectbox("Or type the item name", list(products), index=None, key="pick",
                 format_func=lambda i: f"{products[i]['name']} - ₹{products[i]['selling_price']}",
                 placeholder="Start typing...", on_change=picked)
    if "msg" in ss:
        st.warning(ss.pop("msg"))
    for pid, qty in list(ss.cart.items()):
        a, b, c, d = st.columns([4, 1, 1, 2])
        a.write(f"**{products[pid]['name']}** × {qty}")
        b.button("−", key=f"less{pid}", on_click=less, args=(pid,))
        c.button("+", key=f"more{pid}", on_click=add, args=(pid,))
        d.write(f"₹{products[pid]['selling_price'] * qty:.2f}")
with right:
    st.metric("Total", f"₹{total():.2f}")
    if st.button("Cash", type="primary", disabled=not ss.cart, width="stretch"):
        save("cash")
    if st.button("UPI", disabled=not ss.cart, width="stretch"):
        ss.paying = True
        st.rerun()