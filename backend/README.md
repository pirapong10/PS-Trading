# PS-Trading Phase 01 Backend

New modular FastAPI foundation. Legacy quant_gateway.py remains untouched.

Install: pip install -r backend/requirements.txt
Copy backend/.env.example to repository root .env, then run:

    uvicorn app.main:app --app-dir backend --reload --port 8000

Endpoints:
- GET /api/v1/health/live
- GET /api/v1/health/ready
- GET /api/v1/mt5/status
- GET /api/v1/mt5/symbols

MT5 is disabled by default. Enable only on Windows with a verified demo account. Phase 01 is read-only; there is no order execution API.
