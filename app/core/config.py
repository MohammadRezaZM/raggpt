import os
from dotenv import load_dotenv
from typing import Optional


load_dotenv()


class Settings:
    """
    Centralized application settings.
    """

    AVALAI_API_KEY: str = os.getenv("AVALAI_API_KEY")
    AVALAI_BASE_URL: str = os.getenv("AVALAI_BASE_URL")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4")
    DATABASE_URL: str = os.getenv("DATABASE_URL")
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "yek_ramz_kheli_kheli_sakht_va_toolani_123456"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # LLM Settings
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "150"))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    LLM_TOP_P: float = float(os.getenv("LLM_TOP_P", "0.9"))
    LLM_REPEAT_PENALTY: float = float(os.getenv("LLM_REPEAT_PENALTY", "1.25"))
    LLM_N_CTX: int = int(os.getenv("LLM_N_CTX", "4096"))
    LLM_N_THREADS: int = int(os.getenv("LLM_N_THREADS", "4"))
    LLM_N_BATCH: int = int(os.getenv("LLM_N_BATCH", "256"))


settings = Settings()

