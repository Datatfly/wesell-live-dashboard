# WeSell Live Advertising Dashboard

**Live Marketing Campaigns Analytics Dashboard using WeSell API and Streamlit**

## Features
- Live marketing campaign analytics.
- Orders and revenue KPIs.
- Campaign performance comparison.
- Campaign-specific product analysis.
- Interactive charts and recommendations.
- Data caching for 5 minutes.

## Installation

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env`.

3. Add your WeSell API token to `.env` locally.

   **Never upload `.env` to GitHub.**

4. Run the dashboard:

   ```bash
   streamlit run app.py
   ```

## API Endpoints

- `/api/v1/reports/traffic-sources`
- `/api/v1/reports/orders-analytics`

## Security

Keep your API token private. The `.env` file is excluded from Git tracking.