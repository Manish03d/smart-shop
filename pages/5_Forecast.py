import datetime
import os
import numpy as np
import pandas as pd
import requests
import streamlit as st
from xgboost import XGBRegressor

st.set_page_config(page_title="Forecast", layout="wide")
import auth
auth.check()
URL = st.secrets["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
HEAD = {"apikey": st.secrets["SUPABASE_KEY"]}
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
today = datetime.datetime.now(IST).date()
FILE = "sales_sample.csv"
FEATURES = ["product_id", "weekday", "day", "month", "recent"]

def get(path):
    r = st.session_state.http.get(URL + path, headers=HEAD, timeout=20)
    if not r.ok:
        st.error(r.text)
        st.stop()
    return r.json()

def make_sample(ids):
    rng = np.random.default_rng(42)
    dates = pd.date_range(end=today - datetime.timedelta(days=1), periods=365)
    frames = []
    for pid in ids:
        base = rng.uniform(3, 15)
        boost = np.where(dates.weekday >= 5, 1.4, 1.0) * np.where(dates.day <= 5, 1.3, 1.0)
        frames.append(pd.DataFrame({"date": dates, "product_id": pid,
                                    "qty": rng.poisson(base * boost)}))
    pd.concat(frames).to_csv(FILE, index=False)

def features(df):
    df = df.sort_values(["product_id", "date"]).copy()
    df["weekday"] = df.date.dt.weekday
    df["day"] = df.date.dt.day
    df["month"] = df.date.dt.month
    # average of 28 days, ending 7 days earlier, so it is known in advance
    df["recent"] = df.groupby("product_id").qty.transform(
        lambda s: s.shift(7).rolling(28).mean())
    return df

def train(df):
    model = XGBRegressor(n_jobs=1, n_estimators=200, max_depth=4, learning_rate=0.05)
    return model.fit(df[FEATURES], df.qty)

st.title("Demand forecast")
st.warning("This uses SAMPLE (synthetic) sales data, not your real bills.")
products = {p["id"]: p for p in get("products?select=*&order=name")}
if st.button("Create new sample data") or not os.path.exists(FILE):
    make_sample(list(products))

history = pd.read_csv(FILE, parse_dates=["date"])
history = history[history.product_id.isin(products)]
if history.empty:
    st.info("Add products, then create sample data.")
    st.stop()

# 1. Test on the last 30 days, which the model does not see in training
data = features(history).dropna()
cut = data.date.max() - pd.Timedelta(days=30)
old, new = data[data.date <= cut], data[data.date > cut]
predicted = train(old).predict(new[FEATURES]).clip(0)
xgb_error = np.abs(new.qty - predicted).mean()
avg_error = np.abs(new.qty - new.recent).mean()
use_xgb = xgb_error < avg_error

a, b, c = st.columns(3)
a.metric("XGBoost error (units/day)", f"{xgb_error:.2f}")
b.metric("Simple average error", f"{avg_error:.2f}")
c.metric("Method used", "XGBoost" if use_xgb else "Average")

# 2. Forecast the coming days
days = st.slider("Days the order must cover", 1, 7, 7)
last = history.date.max()
start = pd.Timestamp(today)
if (start - last).days != 1:
    st.info("The sample data is old. Click 'Create new sample data'.")
    st.stop()
future = pd.DataFrame([(d, pid, np.nan) for pid in history.product_id.unique()
                       for d in pd.date_range(start, periods=7)],
                      columns=["date", "product_id", "qty"])
ahead = features(pd.concat([history, future], ignore_index=True))
ahead = ahead[(ahead.date >= start) & (ahead.date < start + pd.Timedelta(days=days))].copy()
ahead["forecast"] = (train(data).predict(ahead[FEATURES]).clip(0)
                     if use_xgb else ahead.recent)

errors = new.qty - (predicted if use_xgb else new.recent)
spread = errors.groupby(new.product_id).std()

stock = {}
for x in get("stock_batches?select=product_id,quantity,expiry_date&quantity=gt.0"):
    if not x["expiry_date"] or x["expiry_date"] >= today.isoformat():
        stock[x["product_id"]] = stock.get(x["product_id"], 0) + x["quantity"]

rows = []
for pid, demand in ahead.groupby("product_id").forecast.sum(min_count=1).items():
    if pd.isna(demand) or pid not in spread:
        continue
    safety = 1.65 * spread[pid] * np.sqrt(days)
    have = stock.get(pid, 0)
    rows.append({"Product": products[pid]["name"], "Forecast": round(float(demand)),
                 "Safety stock": int(np.ceil(safety)), "In stock": have,
                 "Suggested order": int(max(np.ceil(demand + safety - have), 0))})
st.dataframe(rows, hide_index=True)