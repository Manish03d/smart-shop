# Smart Shop

Billing and stock management for a small shop, with demand forecasting.

**Live demo:** https://manish-smart-shop.streamlit.app/ (password on request)

## Features
- Billing by item search or barcode, with cash and UPI QR
- Stock batches with expiry dates, deducted earliest-expiry first
- Bill cancellation that returns stock to the same batches
- Daily sales report
- Low-stock orders sent through WhatsApp
- Demand forecast and suggested order quantities

## Tech
Python, Streamlit, Supabase (PostgreSQL), XGBoost

## Forecasting
XGBoost is tested on the last 30 days and compared with a 28-day average.
In one run it had an error of 2.81 units/day, against 3.44 for the average.
**The sales data is synthetic**, so real-shop accuracy is unknown.

## Run locally
1. `pip install -r requirements.txt`
2. Add `SUPABASE_URL`, `SUPABASE_KEY`, `UPI_ID` and `APP_PASSWORD`
   to `.streamlit/secrets.toml`
3. `streamlit run app.py`

The database setup SQL is not yet included in this repository.

## Limitations
No GST invoices, offline billing or separate staff accounts.
