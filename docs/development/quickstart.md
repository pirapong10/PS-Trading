# Development Quickstart

## Prerequisites

- Python 3.11+
- Node.js 18+
- MetaTrader 5 terminal (for live trading features)

## Setup

```bash
# 1. Clone and enter the project
cd ps-trading

# 2. Create environment config
cp .env.example .env
# Edit .env with your API keys and MT5 credentials

# 3. Backend setup
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements-dev.txt

# 4. Frontend setup
cd ../frontend
npm install

# 5. Start development servers
# Terminal 1: Backend
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend && npm run dev
```

## Verify

- Backend health: http://localhost:8000/api/v1/health
- API docs: http://localhost:8000/api/docs
- Frontend: http://localhost:5173
