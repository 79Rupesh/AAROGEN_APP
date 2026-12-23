import os
from typing import Literal
from typing import Any, List, Union
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRET = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"  # noqa: S105 - public legacy sentinel explicitly rejected by secure profiles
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
    AAROGEN_INTEGRATION: Literal["off","TEST_ONLY"] = "off"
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
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1", "testserver", "prod.local", "sandbox.local"]
    REDIS_URL: str = ""

    # Mobile OTP & Patient Identity
    OTP_PEPPER: str = Field(
        default="medconnect-otp-hmac-pepper-v1-secure-7f89b1c2d3e4",
        description="HMAC pepper for zero-plaintext OTP verifier storage"
    )
    OTP_EXPIRY_SECONDS: int = 300  # 5 minutes
    OTP_RESEND_COOLDOWN_SECONDS: int = 60  # 60 seconds
    OTP_MAX_ATTEMPTS: int = 5
    MOBILE_REMINDER_MINUTES: int = Field(default=60, ge=1, le=10080)
    MOBILE_MIN_BUILD: int = Field(default=1, ge=1)
    MOBILE_LATEST_BUILD: int = Field(default=10, ge=1)
    MOBILE_MAINTENANCE: bool = False
    SMS_PROVIDER: Literal["mock", "twilio"] = "mock"
    EMAIL_PROVIDER: Literal["mock", "smtp"] = "mock"
    FCM_PROVIDER: Literal["disabled", "synthetic", "fcm_v1"] = "disabled"
    FCM_PROJECT_ID: str = ""
    FCM_SERVICE_ACCOUNT_JSON: str = ""
    OBJECT_STORAGE_PROVIDER: Literal["local", "s3"] = "local"
    S3_ENDPOINT_URL: str = ""
    S3_BUCKET: str = ""
    S3_REGION: str = ""
    KMS_PROVIDER: Literal["local_test", "aws_kms"] = "local_test"
    KMS_ENDPOINT_URL: str = ""
    MALWARE_SCANNER_PROVIDER: Literal["disabled", "clamav", "cloud_verdict"] = "disabled"
    CLAMAV_SOCKET_PATH: str = ""
    CLOUD_SCANNER_ENDPOINT: str = ""
    PROVIDER_CALLBACK_SIGNING_SECRET: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 465
    SMTP_USE_STARTTLS: bool = False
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

        if self.AAROGEN_INTEGRATION == "TEST_ONLY":
            from urllib.parse import urlsplit
            target = urlsplit(self.DATABASE_URL)
            if (self.ENVIRONMENT != "testing" or self.DEBUG or self.MIGRATION_DATABASE_URL
                    or target.scheme != "postgresql+psycopg" or target.hostname != "127.0.0.1"
                    or target.path != "/aarogen_auth004_test" or target.username != "medconnect_app_user"
                    or not target.password or target.query or target.fragment
                    or self.SMS_PROVIDER != "mock" or self.EMAIL_PROVIDER != "mock"
                    or self.FCM_PROVIDER not in {"disabled", "synthetic"}
                    or self.OBJECT_STORAGE_PROVIDER != "local"
                    or self.KMS_PROVIDER != "local_test"
                    or self.MALWARE_SCANNER_PROVIDER != "disabled"
                    or self.ENABLE_VERIFIED_NMC_BREAK_GLASS
                    or any((self.SMTP_HOST, self.SMTP_FROM, self.SMTP_PASSWORD, self.SMTP_USERNAME,
                            self.TWILIO_ACCOUNT_SID, self.TWILIO_AUTH_TOKEN, self.TWILIO_FROM_NUMBER))
                    or not self.ALLOWED_HOSTS or not set(self.ALLOWED_HOSTS) <= {"localhost", "127.0.0.1"}
                    or not self.CORS_ORIGINS or not set(self.CORS_ORIGINS) <= {
                        "https://127.0.0.1:18443", "https://localhost:18443", "https://127.0.0.1:18444"}
                    or self.SECRET_KEY in (INSECURE_DEFAULT_SECRET, self.OTP_PEPPER)
                    or self.OTP_PEPPER == INSECURE_DEFAULT_PEPPER
                    or min(len(self.SECRET_KEY), len(self.OTP_PEPPER)) < 40):
                raise ValueError("Invalid isolated TEST ONLY service configuration")
            if self.REDIS_URL:
                cache = urlsplit(self.REDIS_URL)
                if (cache.scheme != "redis" or cache.hostname not in {"redis","127.0.0.1"}
                        or not cache.password or cache.path != "/0" or cache.query or cache.fragment):
                    raise ValueError("Invalid isolated counter store")

        if is_prod:
            if not self.ALLOWED_HOSTS or "*" in self.ALLOWED_HOSTS:
                raise ValueError(
                    "FATAL SECURITY CONFIGURATION: In production/staging mode, ALLOWED_HOSTS must be explicit and cannot contain '*'."
                )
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

            if self.EMAIL_PROVIDER == "smtp" and (not self.SMTP_HOST or not self.SMTP_FROM):
                raise ValueError("SMTP provider requires SMTP_HOST and SMTP_FROM in production/staging.")
            if self.FCM_PROVIDER == "fcm_v1" and not self.FCM_PROJECT_ID:
                raise ValueError("FCM v1 provider requires FCM_PROJECT_ID in production/staging.")
            if self.OBJECT_STORAGE_PROVIDER == "s3":
                if not self.S3_ENDPOINT_URL.startswith("https://") or not self.S3_BUCKET:
                    raise ValueError("S3 storage provider requires https:// S3_ENDPOINT_URL and S3_BUCKET.")
            if self.KMS_PROVIDER == "aws_kms" and not self.KMS_ENDPOINT_URL.startswith("https://"):
                raise ValueError("AWS KMS provider requires https:// KMS_ENDPOINT_URL.")
            if self.MALWARE_SCANNER_PROVIDER == "cloud_verdict" and not self.CLOUD_SCANNER_ENDPOINT.startswith("https://"):
                raise ValueError("Cloud malware scanner requires https:// CLOUD_SCANNER_ENDPOINT.")
            if self.DEBUG:
                raise ValueError("FATAL SECURITY CONFIGURATION: DEBUG must be False in production/staging.")

        return self


# A test job must never inherit credentials or endpoints from a developer .env.
settings = (Settings(_env_file=None)
            if os.environ.get("AAROGEN_INTEGRATION") == "TEST_ONLY" or os.environ.get("INTEGRATION_JOB") == "TEST_ONLY"
            else Settings())
