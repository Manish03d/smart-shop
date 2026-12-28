import requests
import streamlit as st

st.set_page_config(page_title="Smart Shop", layout="wide")
import auth
auth.check()
URL = st.secrets["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
HEAD = {"apikey": st.secrets["SUPABASE_KEY"]}

def api(method, path, **kwargs):
    r = st.session_state.http.request(method, URL + path, headers=HEAD, timeout=20, **kwargs)
    if not r.ok:
        st.error(r.text)
        st.stop()
    return r.json() if r.text else []

st.title("Products")
products = api("GET", "products?select=*&order=name")
st.dataframe(products, hide_index=True,
             column_order=["code", "name", "category", "cost_price", "selling_price"])

st.subheader("Add product")
suppliers = {s["name"]: s["id"] for s in api("GET", "suppliers?select=id,name")}
with st.form("add", clear_on_submit=True):
    name = st.text_input("Product name")
    category = st.text_input("Category")
    code = st.text_input("QR / barcode number (optional)")
    cost = st.number_input("Cost price", min_value=0.0)
    price = st.number_input("Selling price", min_value=0.0)
    supplier = st.selectbox("Supplier", list(suppliers))
    if st.form_submit_button("Add product"):
        if not name.strip() or price <= 0:
            st.warning("Enter a name and a selling price.")
        else:
            api("POST", "products", json={
                "name": name.strip(), "category": category.strip(),
                "code": code.strip() or None, "cost_price": cost,
                "selling_price": price, "supplier_id": suppliers.get(supplier)})
            st.rerun()

if products:
    st.subheader("Change price")
    by_name = {p["name"]: p for p in products}
    item = by_name[st.selectbox("Product", list(by_name))]
    new_price = st.number_input("New selling price", min_value=0.0,
                                value=float(item["selling_price"]),
                                key=f"price_{item['id']}")
    if st.button("Save price"):
        api("PATCH", f"products?id=eq.{item['id']}", json={"selling_price": new_price})
        st.rerun()