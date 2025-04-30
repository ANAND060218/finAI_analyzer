# FinAI - Local Fundamental Analysis Platform

A simplified, local web application for comprehensive fundamental analysis of Indian listed stocks.

## Quick Start

```bash
# 1. Install Python dependencies
cd backend
pip install -r requirements.txt

# 2. Start the backend server
python run.py

# 3. In a new terminal, start the frontend
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173 in your browser.

## Features

- 🔍 Search Indian listed companies (NSE)
- 📊 Complete fundamental analysis (5-10 years of data)
- 📈 Financial ratios auto-calculated
- 🚩 Red flag detection system
- 📋 Investment summary report
- ⚖️ Multi-company comparison (up to 5)
- 💾 Local SQLite storage

## Tech Stack

- **Backend**: Python + FastAPI + SQLite
- **Frontend**: React + Vite + Recharts
- **Data**: NSE India public APIs

## Project Structure

```
finAI/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app
│   │   ├── database.py       # SQLite connection
│   │   ├── models.py         # SQLAlchemy models
│   │   ├── schemas.py        # Pydantic schemas
│   │   ├── services/
│   │   │   ├── nse_fetcher.py
│   │   │   ├── calculator.py
│   │   │   ├── red_flags.py
│   │   │   └── report.py
│   │   └── routers/
│   │       ├── companies.py
│   │       ├── analysis.py
│   │       └── comparison.py
│   ├── finai.db              # SQLite database
│   ├── requirements.txt
│   └── run.py
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   ├── components/
    │   └── pages/
    └── package.json
```

## Data Sources

Uses only legal, publicly available data:
- NSE India public APIs
- Company annual reports
- Shareholding pattern disclosures

## Disclaimer

This tool is for personal research and learning purposes only. Not financial advice.
