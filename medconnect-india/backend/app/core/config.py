from typing import Literal
from typing import Any, List, Union
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRET = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
INSECURE_DEFAULT_PEPPER = "medconnect-otp-hmac-pepper-v1-secure-7f89b1c2d3e4"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    PROJECT_NAME: str = "AAROGEN"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: Literal["development", "testing", "staging", "production"] = "development"

    @field_validator("ENVIRONMENT", mode="before")
    @classmethod
    def normalize_environment(cls, value):
        normalized = str(value).strip().lower()
        return {"prod": "production", "dev": "development", "test": "testing"}.get(normalized, normalized)
    DEBUG: bool = Field(default=True)

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug_flag(cls, v: Any) -> bool:
        if isinstance(v, bool):
            return v
        if isinstance(v, str):
            val = v.strip().lower()
            if val in {"true", "1", "yes", "on", "t", "dev", "development"}:
                return True
            if val in {"false", "0", "no", "off", "f", "release", "prod", "production"}:
                return False
        return bool(v)

    # Security
    SECRET_KEY: str = Field(
        default="09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7",
        description="Master secret key for internal token signatures"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+psycopg://medconnect:medconnect_secure_pw@localhost:5432/medconnect_db",
        description="Async PostgreSQL connection string"
    )
    MIGRATION_DATABASE_URL: str | None = None

    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            origins = [i.strip().rstrip("/") for i in v.split(",") if i.strip()]
            if "*" in origins:
                raise ValueError("CORS_ORIGINS cannot contain '*' when credentialed cookies are enabled")
            return origins
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json or text

    # Trusted reverse proxies for safe client IP extraction
    TRUSTED_PROXIES: List[str] = ["127.0.0.1", "::1"]

    # Mobile OTP & Patient Identity
    OTP_PEPPER: str = Field(
        default="medconnect-otp-hmac-pepper-v1-secure-7f89b1c2d3e4",
        description="HMAC pepper for zero-plaintext OTP verifier storage"
    )
    OTP_EXPIRY_SECONDS: int = 300  # 5 minutes
    OTP_RESEND_COOLDOWN_SECONDS: int = 60  # 60 seconds
    OTP_MAX_ATTEMPTS: int = 5
    SMS_PROVIDER: Literal["mock", "twilio"] = "mock"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 465
    SMTP_FROM: str = ""
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    ENABLE_VERIFIED_NMC_BREAK_GLASS: bool = Field(
        default=False,
        description="Disabled by default until live NMC/HPR practitioner verification API is integrated"
    )

    @model_validator(mode="after")
    def validate_production_guards(self) -> "Settings":
        """Strict fail-safe validation to prevent insecure defaults in production."""
        is_prod = self.ENVIRONMENT in {"production", "staging"}
        if "*" in self.CORS_ORIGINS:
            raise ValueError("Credentialed CORS requires explicit origins")

        if is_prod:
            if self.SECRET_KEY in {INSECURE_DEFAULT_SECRET, "dev-insecure-secret-key-change-in-production"} or len(self.SECRET_KEY) < 32 or "change" in self.SECRET_KEY.lower() or "replace" in self.SECRET_KEY.lower():
                raise ValueError(
                    "FATAL SECURITY CONFIGURATION: In production mode, SECRET_KEY must be a "
                    "cryptographically secure secret with at least 32 characters, and cannot "
                    "use the development default."
                )

            if self.OTP_PEPPER in {INSECURE_DEFAULT_PEPPER, self.SECRET_KEY} or len(self.OTP_PEPPER) < 32 or "replace" in self.OTP_PEPPER.lower():
                raise ValueError(
                    "FATAL SECURITY CONFIGURATION: In production mode, OTP_PEPPER must be a "
                    "cryptographically secure secret with at least 32 characters, and cannot "
                    "use the development default."
                )

            if self.SMS_PROVIDER.lower() == "mock":
                raise ValueError(
                    "FATAL SECURITY CONFIGURATION: In production mode, SMS_PROVIDER cannot be 'mock'. "
                    "A verified enterprise provider (e.g. twilio, gupshup) must be configured."
                )

            if self.SMS_PROVIDER.lower() == "twilio":
                if not self.TWILIO_ACCOUNT_SID or not self.TWILIO_AUTH_TOKEN or not self.TWILIO_FROM_NUMBER:
                    raise ValueError(
                        "FATAL SECURITY CONFIGURATION: Twilio provider selected in production but "
                        "TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, or TWILIO_FROM_NUMBER is missing."
                    )

        return self


settings = Settings()
