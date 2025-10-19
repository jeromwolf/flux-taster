"""
Flux-Fly Test Platform - Configuration
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""

    # Application
    APP_NAME: str = "Flux-Fly Test Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # API
    API_PREFIX: str = "/api"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./test_platform.db"
    DATABASE_ECHO: bool = False

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",  # Vite dev server
        "http://localhost:8080",
    ]

    # WebSocket
    WS_MESSAGE_QUEUE_SIZE: int = 100

    # Test Execution
    DEFAULT_TIMEOUT_SECONDS: int = 30
    MAX_RETRY_COUNT: int = 3
    MAX_CONCURRENT_EXECUTIONS: int = 10

    # SOAP
    SOAP_TIMEOUT: int = 30
    SOAP_STRICT: bool = False

    # REST
    REST_TIMEOUT: int = 30
    REST_VERIFY_SSL: bool = True

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
