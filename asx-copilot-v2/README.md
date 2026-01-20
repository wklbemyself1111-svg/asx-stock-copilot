# ASX Stock Copilot (Python MVP v2)

This is a runnable starter project:
- FastAPI API endpoints (for GPT Actions later)
- APScheduler background jobs
- EODHD quote/news polling
- Bucket-aware alerts
- Email notifications (SMTP)
- Daily brief emailed after market close (Sydney time)

## Quick start

1) Unzip
2) Copy `.env.example` to `.env` and fill in:
   - EODHD_API_KEY
   - SMTP settings

3) Create venv + install deps

Mac/Linux:
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

4) Seed DB with sample holdings/watchlist:
```bash
python scripts/init_db.py
```

5) Run the server:
```bash
uvicorn app.main:app --reload
```

## API endpoints

- GET http://127.0.0.1:8000/api/portfolio
- GET http://127.0.0.1:8000/api/watchlist
- GET http://127.0.0.1:8000/api/quotes
- GET http://127.0.0.1:8000/api/alerts
- GET http://127.0.0.1:8000/api/brief/latest

## Notes

- EODHD endpoints vary by plan; if your responses differ, update `app/services/eodhd.py` normalization.
- Polling runs continuously in this MVP; you can add market-hours gating later.
