from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Config(BaseSettings):
    DATABASE_URL: str 
    TELEGRAM_API: str
    REDIS_HOST:str
    REDIS_PORT:int
    SOLANA_RPC_URL:str
    WALLET_ADDRESS:str 

    model_config = SettingsConfigDict(
        case_sensitive=False,
        env_file=Path(__file__).resolve().parent.parent.parent / ".env",  # Adjusted to point to the root directory
        env_file_encoding="utf-8",
    )

config = Config()

# class Settings:
#     PROJECT_NAME: str = "Xmarks"
#     PROJECT_VERSION: str = "0.0.1"
#     PROJECT_DESCRIPTION: str = "API for Xmarks; the ultimate premium bookmark managment system for X (former twitter)"
    
