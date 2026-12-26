import json, logging
from datetime import datetime, timezone
from functools import lru_cache
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config=SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)
    app_name:str="PS Trading Intelligence OS"
    app_version:str="0.1.0"
    log_level:str="INFO"
    cors_origins:list[str]=["http://localhost:5173"]
    database_url:str="sqlite+aiosqlite:///./ps_trading.db"
    redis_url:str|None=None
    mt5_enabled:bool=False
    mt5_require_demo:bool=True
    mt5_path:str|None=None
    mt5_login:int|None=None
    mt5_password:SecretStr|None=None
    mt5_server:str|None=None
    ai_provider:str="deepseek"
    ai_base_url:str="https://api.deepseek.com"
    ai_model:str="deepseek-chat"
    ai_api_key:SecretStr|None=None

@lru_cache(maxsize=1)
def get_settings(): return Settings()

class JsonFormatter(logging.Formatter):
    def format(self,record):
        return json.dumps({"timestamp":datetime.now(timezone.utc).isoformat(),"level":record.levelname,"logger":record.name,"message":record.getMessage()},ensure_ascii=False)

def configure_logging(level="INFO"):
    handler=logging.StreamHandler(); handler.setFormatter(JsonFormatter())
    root=logging.getLogger(); root.handlers.clear(); root.addHandler(handler); root.setLevel(getattr(logging,level.upper(),logging.INFO))
