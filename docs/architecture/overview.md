# Architecture Overview

## System Architecture

PS-Trading is a **Modular Monolith** designed for a single-user, single-VPS deployment.

```
┌────────────────────────────────────────────────┐
│                  Frontend (React)               │
│              React + TypeScript + Vite           │
└──────────────────┬─────────────────────────────┘
                   │ HTTP/REST
┌──────────────────▼─────────────────────────────┐
│                Backend (FastAPI)                 │
│  ┌─────┐ ┌──────────┐ ┌──────────────────┐     │
│  │ API │→│ Services  │→│  Integrations    │     │
│  └─────┘ └──────────┘ │  ├── MT5         │     │
│                        │  └── AI Provider │     │
│                        └──────────────────┘     │
│  ┌──────────┐ ┌────────────┐                    │
│  │ Database │ │  Workers   │                    │
│  │ (SQLite) │ │ (Async BG) │                    │
│  └──────────┘ └────────────┘                    │
└─────────────────────────────────────────────────┘
```

## Design Principles

- **Modular Monolith** — Logically separated modules, single deployment unit
- **Clean Architecture** — Dependencies flow inward (API → Services → Core)
- **Feature-first** — Code organized by business domain, not technical layer

## Key Documents

- [Project Structure Specification (PSS)](pss.md)
- [Dependency Rules](dependency-rules.md)
- [Data Flow](data-flow.md)
