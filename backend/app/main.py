import asyncio, logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from app.core import Settings,get_settings,configure_logging
from app.mt5_adapter import MT5Adapter


def create_app(settings:Settings|None=None):
    cfg=settings or get_settings(); configure_logging(cfg.log_level); log=logging.getLogger("ps_trading")
    engine=create_async_engine(cfg.database_url,pool_pre_ping=True); state={"db":"not_connected","db_error":None,"redis":"not_configured" if not cfg.redis_url else "not_connected","redis_error":None,"redis_client":None}
    mt5=MT5Adapter(cfg.mt5_enabled,cfg.mt5_require_demo,cfg.mt5_path,cfg.mt5_login,cfg.mt5_password.get_secret_value() if cfg.mt5_password else None,cfg.mt5_server)
    @asynccontextmanager
    async def lifespan(app):
        try:
            async with engine.connect() as conn: await conn.execute(text("SELECT 1"))
            state["db"]="connected"
        except Exception as exc: state["db"]="unavailable"; state["db_error"]=type(exc).__name__; log.exception("Database connectivity check failed")
        if cfg.redis_url:
            try:
                from redis.asyncio import Redis
                state["redis_client"]=Redis.from_url(cfg.redis_url,socket_connect_timeout=2,socket_timeout=2)
                await state["redis_client"].ping(); state["redis"]="connected"
            except Exception as exc: state["redis"]="unavailable"; state["redis_error"]=type(exc).__name__; log.exception("Redis connectivity check failed")
        await asyncio.to_thread(mt5.connect)
        yield
        await asyncio.to_thread(mt5.disconnect)
        if state["redis_client"] is not None: await state["redis_client"].aclose()
        await engine.dispose()
    app=FastAPI(title=cfg.app_name,version=cfg.app_version,lifespan=lifespan)
    app.state.mt5=mt5; app.state.resources=state
    app.add_middleware(CORSMiddleware,allow_origins=cfg.cors_origins,allow_credentials=True,allow_methods=["GET","OPTIONS"],allow_headers=["Authorization","Content-Type","X-Request-ID"])
    @app.get("/api/v1/health/live")
    async def live(): return {"status":"alive"}
    @app.get("/api/v1/health/ready")
    async def ready(request:Request):
        s=request.app.state.resources; deps={"database":{"status":s["db"],"error":s["db_error"]},"redis":{"status":s["redis"],"error":s["redis_error"]},"mt5":request.app.state.mt5.status()}
        return {"status":"ready" if s["db"]=="connected" else "degraded","trading_enabled":False,"dependencies":deps}
    @app.get("/api/v1/mt5/status")
    async def mt5_status(request:Request): return request.app.state.mt5.status()
    @app.get("/api/v1/mt5/symbols")
    async def symbols(request:Request):
        adapter=request.app.state.mt5
        if not adapter.status()["connected"]: raise HTTPException(503,"MT5_NOT_CONNECTED; simulated symbols are never returned")
        try: rows=adapter.symbols()
        except RuntimeError as exc: raise HTTPException(503,str(exc)) from exc
        return {"source":"broker","count":len(rows),"symbols":rows}
    return app

app=create_app()
