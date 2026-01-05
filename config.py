import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    AVALAI_API_KEY: str = os.getenv('AVALAI_API_KEY')
    AVALAI_BASE_URL: str = os.getenv('AVALAI_BASE_URL')
    DATABASE_URL: str = os.getenv('DATABASE_URL')
    SECRET_KEY: str = os.getenv("SECRET_KEY", "yek_ramz_kheli_kheli_sakht_va_toolani_123456")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
settings = Settings()
