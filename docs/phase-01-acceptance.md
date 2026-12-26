# Phase 01 Acceptance Criteria

- [ ] Backend starts on Python 3.11+.
- [ ] GET /api/v1/health/live returns 200.
- [ ] GET /api/v1/health/ready reports DB, Redis, and MT5 independently.
- [ ] Database readiness uses a real SELECT 1 query.
- [ ] Redis without URL reports not_configured.
- [ ] MT5 is disabled by default and rejects non-demo accounts by default.
- [ ] MT5 symbol list is broker-sourced only.
- [ ] MT5 unavailable returns 503; no fake price/account/symbol fallback.
- [ ] No order-send endpoint exists in Phase 01.
- [ ] Existing quant_gateway.py and main branch remain unchanged.
- [ ] Unit tests pass on local Windows environment.

## Local verification (PowerShell)

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r backend/requirements.txt
    uvicorn app.main:app --app-dir backend --reload --port 8000

In another terminal:

    cd backend
    pytest ../tests/backend/ -q

GitHub source writes do not execute these tests. Record actual local output before marking Phase 01 complete.
