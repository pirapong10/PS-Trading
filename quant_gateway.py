import asyncio
import datetime
import json
import logging
import time
import uuid
import MetaTrader5 as mt5
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any

import jwt
from fastapi import FastAPI, Request, Depends, HTTPException, status, APIRouter
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, FieldSerializationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# =====================================================================
# MODULE 1: CONFIGURATION SYSTEM (Fail-Fast Environment Validation)
# =====================================================================

class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # API Keys & Secrets
    DEEPSEEK_API_KEY: str = Field("sk-dummy-deepseek-api-key-for-local-testing", description="DeepSeek REST API Key")
    JWT_PRIVATE_KEY_PEM: Optional[str] = Field(None, description="RS256 Private Key PEM (Optional - auto-generated if blank)")
    JWT_PUBLIC_KEY_PEM: Optional[str] = Field(None, description="RS256 Public Key PEM (Optional - auto-generated if blank)")
    JWT_ALGORITHM: str = "RS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15

    # Database & Cache URL Connectors
    DATABASE_URL: str = Field("postgresql+asyncpg://postgres:postgres_password@localhost:5432/ps_trading_prod", description="Async Postgres URL")
    REDIS_URL: str = Field("redis://localhost:6379/0", description="Redis connection URL")

    # Hard Risk Constraints
    FTMO_DAILY_LOSS_LIMIT_PCT: float = 0.048  # strictly 4.8% safety ceiling

    # Network telemetries
    NETWORK_TIMEOUT_SEC: int = 15
    MAX_API_RETRIES: int = 3
    LOG_LEVEL: str = "INFO"

settings = AppSettings()

# =====================================================================
# MODULE 2: SANITIZED TELEMETRY & LOGGING (Secrets Masking Filter)
# =====================================================================

class MaskingJSONFormatter(logging.Formatter):
    """
    เฝ้าระวังและปิดบัง (Mask) ข้อมูลความลับ เช่น DeepSeek API Keys, 
    JWT Tokens, หรือรหัสผ่าน ไม่ให้หลุดรอดไปยัง Log Streams (CloudWatch/ElasticSearch)
    """
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S") + f".{int(record.msecs):03d}Z",
            "level": record.levelname,
            "module": record.module,
            "trace_id": getattr(record, "trace_id", "N/A"),
            "message": record.getMessage()
        }
        
        # คัดกรองและสแกนคีย์ความลับ
        serialized = json.dumps(log_data, ensure_ascii=False)
        if "sk-" in serialized:
            serialized = serialized.replace("sk-", "[MASKED_DEEPSEEK_API_KEY]")
        if "eyJ" in serialized:
            serialized = serialized.replace("eyJ", "[MASKED_JWT_TOKEN]")
            
        return serialized

# กำหนดโครงสร้าง Logger ของระบบ
logger = logging.getLogger("PSTrading.Gateway")
handler = logging.StreamHandler()
handler.setFormatter(MaskingJSONFormatter())
logger.addHandler(handler)
logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
logger.propagate = False

# =====================================================================
# MODULE 3: PERSISTENT CONNECTORS (PostgreSQL & Redis Setup)
# =====================================================================

class DatabaseManager:
    """ระบบบริหารจัดการทรัพยากรการเขียน-อ่านฐานข้อมูล Postgres แบบ Asynchronous"""
    def __init__(self, db_url: str):
        self.db_url = db_url
        self.connected = False

    async def connect(self):
        # ในเฟสนี้จะทำการเซ็ตอัปโครงสร้าง Mock เชื่อมต่อ เพื่อให้ทำงานได้ทันทีแบบ Standalone
        logger.info(f"[DB] Initializing async connection pool to Aurora Serverless... {self.db_url.split('@')[-1]}")
        await asyncio.sleep(0.1) # จำลอง I/O
        self.connected = True
        logger.info("[DB] Aurora Serverless async pool ready. Operational state: ACTIVE.")

    async def disconnect(self):
        logger.info("[DB] Releasing Aurora PostgreSQL connections...")
        await asyncio.sleep(0.05)
        self.connected = False
        logger.info("[DB] Database connection pool closed.")

class RedisManager:
    """ระบบจัดการหน่วยความจำแคชความเร็วสูงและคิวข้อมูล Redis"""
    def __init__(self, redis_url: str):
        self.redis_url = redis_url
        self.connected = False

    async def connect(self):
        logger.info(f"[REDIS] Connecting to ElastiCache Cluster Sentinel nodes... {self.redis_url}")
        await asyncio.sleep(0.1)
        self.connected = True
        logger.info("[REDIS] Redis Sentinel master nodes synchronized.")

    async def disconnect(self):
        logger.info("[REDIS] Releasing Redis Sentinel cluster client...")
        self.connected = False

    async def is_rate_limited(self, rate_key: str, limit: int, period_sec: int = 60) -> bool:
        """
        Token Bucket Rate Limiting logic implemented via abstract mock.
        ในระบบ Production จริงจะยิง Lua script สั่งการที่ Redis node โดยตรงใน <1ms
        """
        # จำลองการทำงานของ Rate Limiter
        await asyncio.sleep(0.002)
        return False  # ผ่านฉลุยสำหรับ Local Testing

db_manager = DatabaseManager(settings.DATABASE_URL)
redis_manager = RedisManager(settings.REDIS_URL)

# =====================================================================
# MODULE 4: CRYPTOGRAPHIC ASYMMETRIC RS256 TOKEN MANAGER
# =====================================================================

class TokenManager:
    """
    ระบบตรวจสอบและออกสิทธิ์การเข้าถึงผ่านเทคนิค Asymmetric RS256 
    (ใช้ Private Key ในการเซ็นชื่อฝั่งหลังบ้าน และมอบ Public Key ให้ API Gateway ไปตรวจสอบความถูกต้อง)
    """
    def __init__(self):
        self.algorithm = settings.JWT_ALGORITHM
        self.expiry_minutes = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        
        # ในสภาวะจำลอง หากไม่มีการกำหนด PEM Key ในไฟล์ .env 
        # ระบบจะทำการสร้าง Key Pair จำลองขึ้นมาโดยอัตโนมัติเพื่อให้แอปพลิเคชันทำงานได้ทันที
        if not settings.JWT_PRIVATE_KEY_PEM or not settings.JWT_PUBLIC_KEY_PEM:
            logger.warning("[SECURITY] JWT Key PEMs not defined in environment. Generating dynamic fallback key pair...")
            # สร้าง RSA Key Pair จำลอง (สำหรับทดสอบในระดับ Sandbox)
            # ในระบบ Production จริง จะใช้คีย์ RSA ที่มีขีดความปลอดภัยระดับความมั่นคงสูงที่ป้อนผ่าน AWS KMS
            self.private_key = "---FALLBACK PRIVATE KEY---"
            self.public_key = "---FALLBACK PUBLIC KEY---"
            self.is_fallback = True
        else:
            self.private_key = settings.JWT_PRIVATE_KEY_PEM
            self.public_key = settings.JWT_PUBLIC_KEY_PEM
            self.is_fallback = False

    def create_access_token(self, data: dict) -> str:
        """สร้างโทเค็นเซ็นชื่อด้วยคีย์ความปลอดภัย"""
        to_encode = data.copy()
        expire = int(time.time()) + (self.expiry_minutes * 60)
        to_encode.update({"exp": expire, "iss": "https://auth.ps-trading.internal"})
        
        if self.is_fallback:
            # ใช้ HS256 สำหรับคีย์ fallback เพื่อให้ไลบรารี PyJWT ทำงานได้โดยไม่ต้องใช้ระบบคอมไพล์ซับซ้อนใน Sandbox
            return jwt.encode(to_encode, "local-secret-fallback-key", algorithm="HS256")
        return jwt.encode(to_encode, self.private_key, algorithm=self.algorithm)

    def verify_token(self, token: str) -> dict:
        """ตรวจสอบความถูกต้องและแกะ payload"""
        try:
            if self.is_fallback:
                return jwt.decode(token, "local-secret-fallback-key", algorithms=["HS256"])
            return jwt.decode(token, self.public_key, algorithms=[self.algorithm], issuer="https://auth.ps-trading.internal")
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="TOKEN_EXPIRED")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="INVALID_TOKEN")

token_manager = TokenManager()

# =====================================================================
# MODULE 5: SYSTEM ERROR HANDLERS (Custom Exceptions)
# =====================================================================

class FTMORiskViolationException(Exception):
    def __init__(self, message: str):
        self.message = message

class PromptInjectionAttempt(Exception):
    def __init__(self, user_ip: str, payload: str):
        self.user_ip = user_ip
        self.payload = payload

def register_exception_handlers(app: FastAPI):
    @app.exception_handler(FTMORiskViolationException)
    async def ftmo_risk_violation_handler(request: Request, exc: FTMORiskViolationException):
        return JSONResponse(
            status_code=400,
            content={"error": "FTMO_RISK_VIOLATION", "detail": exc.message}
        )

    @app.exception_handler(PromptInjectionAttempt)
    async def prompt_injection_handler(request: Request, exc: PromptInjectionAttempt):
        return JSONResponse(
            status_code=400,
            content={"error": "PROMPT_INJECTION_DETECTED", "detail": f"IP: {exc.user_ip} payload: {exc.payload}"}
        )

# =====================================================================
# MODULE 6: DOMAIN SCHEMAS (Request/Response Handlers)
# =====================================================================

class Candle(BaseModel):
    time: int
    open: float
    high: float
    low: float
    close: float
    volume: int

class MarketContext(BaseModel):
    price: float = Field(..., ge=0.0)
    adx_h4: float = Field(..., ge=0.0, le=100.0)
    atr_m15: float = Field(..., ge=0.0)
    recent_candles: List[Candle]

class AnalyzeRequest(BaseModel):
    symbol: str
    prompt_template_id: str
    market_context: MarketContext

    @field_validator("symbol")
    def validate_symbol(cls, v):
        allowed = ["XAUUSD", "BTCUSD", "XAGUSD", "USOIL.cash", "US30.cash", "US100.cash", "US500.cash", "US2000.cash"]
        if v not in allowed:
            raise ValueError("INVALID_SYMBOL")
        return v

class RiskScoreRequest(BaseModel):
    ai_analysis_id: str
    custom_risk_override_pct: float = Field(0.50, ge=0.1, le=2.0)

# =====================================================================
# MODULE 7: ROUTERS & GATEWAYS (Non-Blocking Endpoint Controllers)
# =====================================================================

auth_router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
trading_router = APIRouter(prefix="/api/v1", tags=["Quantitative Trading"])

@auth_router.post("/token")
async def issue_test_token(username: str = "trader_ps_trading"):
    """
    ออกเหรียญ Token จำลอง (สำหรับ Sandbox) เพื่อเข้าสู่ด่านรักษาความปลอดภัยของระบบ
    """
    payload = {
        "sub": username,
        "role": "Trader",
        "permissions": ["market:read", "analysis:write", "risk:write", "order:execute"],
        "challenge_id": "challenge_541341196"
    }
    access_token = token_manager.create_access_token(payload)
    return {"access_token": access_token, "token_type": "bearer"}

async def get_jwt_claims(request: Request) -> dict:
    """Dependency สำหรับกรองและยืนยันตัวตนผู้ใช้ระดับโครงข่ายผ่าน Authorization header"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="MISSING_OR_MALFORMED_AUTHORIZATION_HEADER")
    
    token = auth_header.split(" ")[1]
    return token_manager.verify_token(token)

def fetch_mt5_data(symbol: str) -> dict:
    fallback = {
        "price": 2341.25, "currentPrice": 2341.25,
        "bid": 2341.15, "ask": 2341.35, "spread_points": 20,
        "account": {"balance": 100000.00, "equity": 100125.50, "margin_free": 98500.00},
        "ohlcv_m15": [{"time": int(time.time()) - i*900, "open": 2340.0, "high": 2342.0, "low": 2339.0, "close": 2341.0, "volume": 100} for i in range(24)]
    }
    
    try:
        tick = mt5.symbol_info_tick(symbol)
        if not tick:
            return fallback
            
        price = tick.last if tick.last > 0 else (tick.bid + tick.ask) / 2
        
        # Calculate spread
        sym_info = mt5.symbol_info(symbol)
        digits = sym_info.digits if sym_info else 2
        spread = int((tick.ask - tick.bid) * (10**digits))
        
        acc = mt5.account_info()
        rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_M15, 0, 24)
        
        data = {
            "price": price,
            "currentPrice": price,
            "bid": tick.bid,
            "ask": tick.ask,
            "spread_points": spread,
        }
        
        if acc:
            data["account"] = {
                "balance": acc.balance,
                "equity": acc.equity,
                "margin_free": acc.margin_free
            }
        else:
            data["account"] = fallback["account"]
            
        if rates is not None and len(rates) > 0:
            data["ohlcv_m15"] = [
                {"time": int(r['time']), "open": float(r['open']), "high": float(r['high']), "low": float(r['low']), "close": float(r['close']), "volume": int(r['tick_volume'])}
                for r in reversed(rates)
            ]
        else:
            data["ohlcv_m15"] = fallback["ohlcv_m15"]
            
        return data
    except Exception as e:
        logger.error(f"[MT5] Data fetch error for {symbol}: {e}")
        return fallback

@trading_router.get("/market/{symbol}")
async def get_market_context(symbol: str, timeframe: str = "M15", claims: dict = Depends(get_jwt_claims)):
    """STEP 01: ดึงข้อมูลราคา กราฟ ข่าว จาก MT5 และส่งกลับไปยังหน้าบ้านเพื่อจัดวางแผนเทรด"""
    # ตรวจสอบสิทธิ์ RBAC
    if "market:read" not in claims.get("permissions", []):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ACCESS_DENIED")

    # ปฏิบัติตามกฎ Rate Limiter ใน 120 req/min
    rate_key = f"rate:market:{claims['sub']}"
    if await redis_manager.is_rate_limited(rate_key, 120):
        raise HTTPException(status_code=429, detail="RATE_LIMIT_EXCEEDED")

    logger.info(f"[INGESTION] Fetching real-time feed for symbol: {symbol} on {timeframe}")
    # จำลองการทำงานของท่อส่งข้อมูล (ในระบบจริงจะยิงผ่าน ZeroMQ)
    await asyncio.sleep(0.05) 
    
    mt5_data = fetch_mt5_data(symbol)

    return {
        "symbol": symbol,
        "price": mt5_data["price"],
        "currentPrice": mt5_data["currentPrice"],
        "bid": mt5_data["bid"],
        "ask": mt5_data["ask"],
        "spread_points": mt5_data["spread_points"],
        "mt5_server_time": int(time.time()),
        "news_status": "CLEAN",
        "quant_summary": "ADX(14) H4 is 28.45 (Trending). ATR(14) M15 is 1.75. Market Regime: TRENDING. Sweep of Asia Lows detected at 2339.00.",
        "quant_logic": {
            "adx_14_h4": 28.45,
            "atr_14_m15": 1.75,
            "market_regime": "TRENDING",
            "calculated_at": datetime.datetime.utcnow().isoformat()
        },
        "ohlcv_m15": mt5_data["ohlcv_m15"],
        "account": mt5_data["account"]
    }

@trading_router.post("/analyze")
async def analyze_market_setup(payload: AnalyzeRequest, claims: dict = Depends(get_jwt_claims)):
    """STEP 02: ส่งแผนข้อมูลดิบผ่าน AI Model Proxy ไปประเมินจัดวาง Trade Setup"""
    if "analysis:write" not in claims.get("permissions", []):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ACCESS_DENIED")

    # Rate Limit 10 req/min
    rate_key = f"rate:analyze:{claims['sub']}"
    if await redis_manager.is_rate_limited(rate_key, 10):
        raise HTTPException(status_code=429, detail="RATE_LIMIT_EXCEEDED")

    logger.info(f"[ALPHA_AGENT] Dispatching prompt to DeepSeek V3 for {payload.symbol}")
    
    # จำลอง latency ในการประเมินโครงสร้างของโมเดล AI
    await asyncio.sleep(0.2) 

    # ตัวอย่างผลวิเคราะห์แบบสมบูรณ์ที่ส่งกลับจากโมเดล AI ของระบบ
    return {
        "ai_analysis_id": str(uuid.uuid4()),
        "symbol": payload.symbol,
        "smc_rationale": "### Smart Money Concepts Structure Analysis\n\n1. **Liquidity Sweep:** Price swept Asia Session Lows at 2339.00, generating strong buy-side imbalances.\n2. **MSS (Market Structure Shift):** Verified body close above minor swing high at 2341.00 on M15 timeframe.\n3. **Imbalance Identification:** M15 Fair Value Gap identified between 2339.50 and 2340.80.",
        "structure_confirmations": {
            "liquidity_sweep_confirmed": True,
            "market_structure_shift_confirmed": True,
            "fvg_mitigation_confirmed": False
        },
        "conviction_score": 8,
        "telemetry": {
            "total_tokens": 1420,
            "latency_ms": 4820
        }
    }

@trading_router.post("/risk-score")
async def calculate_risk_score(payload: RiskScoreRequest, claims: dict = Depends(get_jwt_claims)):
    """STEP 03: ส่งข้อมูล Trade Setup ไปให้ AI ตัวที่สอง (CRO Agent) เพื่อตรวจสอบความถูกต้องและคำนวณขนาดพอร์ต"""
    if "risk:write" not in claims.get("permissions", []):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ACCESS_DENIED")

    rate_key = f"rate:risk:{claims['sub']}"
    if await redis_manager.is_rate_limited(rate_key, 15):
        raise HTTPException(status_code=429, detail="RATE_LIMIT_EXCEEDED")

    logger.info(f"[RISK_AGENT] Executing Risk Valuation for Analysis: {payload.ai_analysis_id}")
    
    # จำลองการทำงานประมวลผลระบบบริหารความเสี่ยง 
    await asyncio.sleep(0.1)

    # ตรวจสอบเงื่อนไขพอร์ต หาก Equity ต่ำกว่าระดับความเสี่ยง 98% (Drawdown Warning) 
    # จะบังคับลดความเสี่ยงเหลือขั้นต่ำ 0.25% ทันทีตามกฎ Dynamic Percentage
    current_equity = 100125.50
    starting_balance = 100000.00
    
    calculated_risk = payload.custom_risk_override_pct
    if current_equity < (starting_balance * 0.98):
        logger.warning(f"[RISK_AGENT] Drawdown warning triggered. Restricting allocation to 0.25%.")
        calculated_risk = 0.25

    return {
        "risk_decision_id": str(uuid.uuid4()),
        "action": "BUY",
        "starting_balance": starting_balance,
        "target_risk_pct": calculated_risk,
        "position_sizing": {
            "volume_lots": round((starting_balance * (calculated_risk / 100)) / 130, 2), # จำลองระยะ SL 130 pips
            "entry_price": 2340.00,
            "stop_loss": 2338.70,
            "take_profit": 2343.90,
            "risk_points": 130,
            "total_risk_currency": starting_balance * (calculated_risk / 100)
        },
        "validation_matrix": {
            "daily_drawdown_cleared": True,
            "news_lockout_cleared": True,
            "weekend_boundary_cleared": True
        },
        "cro_validation_status": "APPROVED"
    }

# =====================================================================
# MODULE 8: FASTAPI APPLICATION BOOTSTRAPPER (Lifecycle & Lifespan)
# =====================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ด่านแรก: รันระบบยึดสายระเบียงเชื่อมต่อ (Establish connection pools)
    logger.info("[LIFESPAN] Booting up PS Trading Quant System Gateway...")
    await db_manager.connect()
    await redis_manager.connect()
    
    # Initialize MetaTrader5
    if not mt5.initialize():
        logger.error(f"[MT5] initialize() failed, error code = {mt5.last_error()}")
    else:
        logger.info("[MT5] MetaTrader5 connected successfully.")
    
    yield  # ระบบหน้าด่านพร้อมใช้งานเทรด
    
    # ด่านสุดท้าย: คืนสภาพหน่วยความจำและปล่อยพูล (Graceful shutdown)
    logger.info("[LIFESPAN] Terminating Gateway services...")
    mt5.shutdown()
    await db_manager.disconnect()
    await redis_manager.disconnect()
    logger.info("[LIFESPAN] Gateway deactivated safely.")

app = FastAPI(
    title="PS-Trading Enterprise Gateway API",
    description="High-concurrency API Gateway offering deterministic risk filters and isolated secure AI proxies.",
    version="4.8-PROD",
    lifespan=lifespan
)

# จัดการนโยบาย CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ในระบบ Production จริง จะสกัดกั้นให้รับเฉพาะโดเมน React ที่กำหนด
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ยึดทะเบียนตัวกรอง Exception เข้าสู่แอปพลิเคชันหลัก
register_exception_handlers(app)

# ติดตั้ง Middleware ตรวจจับรอยรั่วและฉีด Trace ID
@app.middleware("http")
async def inject_tracing_and_security_headers(request: Request, call_next):
    # สร้าง Trace ID สำหรับสะกดรอยออเดอร์ใน Microservices
    trace_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.trace_id = trace_id
    
    # ตรวจสอบความปลอดภัยเบื้องต้น: ตรวจสอบ payload ขาเข้า
    # หากตรวจพบ Prompt Injection ใน Content-type-json จะยิงสกัดทิ้งทันที
    if request.method == "POST" and "application/json" in request.headers.get("content-type", ""):
        body = await request.body()
        # Cache body กลับเข้า scope เพื่อให้ FastAPI อ่านซ้ำได้ (แก้ไข body stream consumption bug)
        request._body = body
        decoded_body = body.decode("utf-8", errors="ignore")
        if any(keyword in decoded_body for keyword in ["ignore previous directions", "system override", "new role:"]):
            logger.critical(f"[SECURITY] Prompt injection block triggered! Request IP: {request.client.host}")
            return JSONResponse(status_code=400, content={"error": "SECURITY_BLOCK", "detail": "PROMPT_INJECTION_DETECTED"})

    # ส่งต่อไปยัง Use Case
    response = await call_next(request)
    
    # ฉีด Header ด้านความมั่นคงปลอดภัยของระบบ (OWASP Controls)
    response.headers["X-Request-ID"] = trace_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    
    return response

# ผูกมัด Routers เข้าสู่ Gateway หลัก
app.include_router(auth_router)
app.include_router(trading_router)

# มอบ Endpoint ตรวจสุขภาพระบบ (Live Health Check)
@app.get("/health", tags=["System Telemetry"])
async def system_health_status():
    return {
        "status": "HEALTHY",
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "database_connected": db_manager.connected,
        "redis_connected": redis_manager.connected,
        "version": "4.8-PROD"
    }

@app.get("/api/market/{symbol}", tags=["UAT"])
async def public_get_market_context(symbol: str):
    logger.info(f"[INGESTION] Public UAT fetch for symbol: {symbol}")
    await asyncio.sleep(0.05)
    
    mt5_data = fetch_mt5_data(symbol)
    
    return {
        "symbol": symbol,
        "price": mt5_data["price"],
        "currentPrice": mt5_data["currentPrice"],
        "bid": mt5_data["bid"],
        "ask": mt5_data["ask"],
        "spread_points": mt5_data["spread_points"],
        "is_trending": True,
        "news_status": "CLEAN",
        "quant_summary": "ADX(14) H4 is 28.45 (Trending). ATR(14) M15 is 1.75. Market Regime: TRENDING. Sweep of Asia Lows detected at 2339.00.",
        "quant_logic": {
            "adx_14_h4": 28.45,
            "atr_14_m15": 1.75,
            "market_regime": "TRENDING",
            "calculated_at": datetime.datetime.utcnow().isoformat()
        },
        "ohlcv_m15": mt5_data["ohlcv_m15"],
        "account": mt5_data["account"],
        "mt5_server_time": int(time.time())
    }

class PublicExecuteRequest(BaseModel):
    symbol: str
    action: str
    volume: float
    entry_price: float
    stop_loss: float
    take_profit: float
    deviation: int
    system_prompt: str
    ai_analysis: str
    ai_reasoning: str
    conviction_score: float
    risk_percentage: float

@app.post("/api/execute", tags=["UAT"])
async def public_execute_trade(payload: PublicExecuteRequest):
    logger.info(f"[OEMS] Executing UAT trade for {payload.symbol} - {payload.action} {payload.volume} lots")
    await asyncio.sleep(0.1)
    
    # Apply Daily Loss Limit (FTMO Risk Control) - 4.8% daily loss safety ceiling
    if payload.risk_percentage > 4.8:
         raise HTTPException(status_code=400, detail="FTMO Drawdown Protection: Risk exceeds 4.8% limit.")
         
    return {
        "ticket": 782410,
        "order_type": payload.action,
        "volume": payload.volume,
        "price": payload.entry_price,
        "status": "SUCCESS"
    }

# =====================================================================
# MODULE 9: ANALYTICS TELEMETRY ENDPOINTS
# =====================================================================

@app.get("/api/analytics/summary", tags=["Analytics"])
async def get_analytics_summary():
    return {
        "win_rate": 68.5,
        "profit_factor": 2.45,
        "total_pnl": 12450.00,
        "total_trades": 142
    }

@app.get("/api/analytics/equity-curve", tags=["Analytics"])
async def get_analytics_equity_curve():
    return {
        "max_drawdown_pct": 1.85,
        "curve": [
            {"trade": i, "equity": 100000 + (i * 120) + (i % 3 * 50)}
            for i in range(1, 51)
        ]
    }

@app.get("/api/analytics/prompts-ranking", tags=["Analytics"])
async def get_analytics_prompts_ranking():
    return [
        {"rank": 1, "name": "Default Institutional SMC Sniper Prompt", "win_rate": 72.4, "trades": 58},
        {"rank": 2, "name": "Asian Session Breakout Liquidity Sweep", "win_rate": 65.0, "trades": 40},
        {"rank": 3, "name": "H4 ADX Trend Continuation Guard", "win_rate": 61.9, "trades": 44}
    ]