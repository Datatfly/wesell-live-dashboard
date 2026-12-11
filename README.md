# WeSell Live Advertising Dashboard

1. Install: `pip install -r requirements.txt`
2. Copy `.env.example` to `.env`.
3. Put your WeSell token in `.env` locally. Never upload `.env` to GitHub.
4. Run: `streamlit run app.py`

Endpoints:
- `/api/v1/reports/traffic-sources`
- `/api/v1/reports/orders-analytics`

Data is cached for 5 minutes. The campaign-products panel verifies `meta.filters.utm_campaign`
before showing product results.
