import os
import warnings
from limits.storage import storage_from_string
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "DataLeakGuard-CV"
    # Database
    DATABASE_URL: str
    # CORS - Use single canonical origin for local development to avoid cookie/CSRF issues
    BACKEND_CORS_ORIGINS: list = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:8000",
    ]
    # Upload settings
    MAX_UPLOAD_SIZE_MB: int = 100
    # SECURITY: AUTH_COOKIE_SECURE defaults to True for production safety.
    # Set to False ONLY for local HTTP development via environment variable.
    # HTTPS requests always receive Secure cookies; TLS-terminating deployments
    # should also set this to True via environment.
    AUTH_SESSION_TTL_HOURS: int = 12
    AUTH_COOKIE_SECURE: bool = True
    AUTH_LOGIN_RATE_LIMIT: str = "5/minute"
    AUTH_REGISTER_RATE_LIMIT: str = "3/hour"
    # SECURITY: Rate-limit storage URI. Defaults to memory:// for local development
    # and testing. PRODUCTION DEPLOYMENTS MUST set AUTH_RATE_LIMIT_STORAGE_URI to a
    # shared backend (e.g., redis://localhost:6379) to enforce limits across workers.
    # A warning is emitted at startup if memory:// is used with AUTH_COOKIE_SECURE=True.
    AUTH_RATE_LIMIT_STORAGE_URI: str = "memory://"
    # Preview token expiration in seconds (default: 1 hour)
    PREVIEW_TOKEN_TTL_SECONDS: int = 3600
    # Signing is deliberately disabled unless an operator configures an
    # external key file/provider. Private key material is never an app setting.
    PROVENANCE_SIGNING_PROVIDER: str = "disabled"
    PROVENANCE_SIGNING_KEY_ID: str = ""
    PROVENANCE_SIGNING_KEY_PATH: str = ""
    # Public-only trusted key registry, JSON mapping key IDs to base64 raw
    # Ed25519 public keys. Retain old IDs here during/after key rotation.
    PROVENANCE_TRUSTED_PUBLIC_KEYS: str = "{}"

    @model_validator(mode="before")
    @classmethod
    def require_explicit_database_url(cls, values):
        database_url = values.get("DATABASE_URL") if isinstance(values, dict) else None
        if not isinstance(database_url, str) or not database_url.strip():
            raise ValueError(
                "DATABASE_URL must be explicitly configured before starting "
                "the application (for example, in backend/.env or the process environment)."
            )
        return values

    @field_validator("AUTH_RATE_LIMIT_STORAGE_URI")
    @classmethod
    def validate_auth_rate_limit_storage_uri(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("AUTH_RATE_LIMIT_STORAGE_URI must not be empty")
        try:
            # Validate that limits recognizes the URI and has its provider
            # installed. The limiter constructs its own runtime storage below.
            storage_from_string(value)
        except Exception:
            raise ValueError(
                "AUTH_RATE_LIMIT_STORAGE_URI must identify an available limits storage backend"
            ) from None
        return value

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Emit security warning if using memory:// rate limiting in production-like config
        if self.AUTH_RATE_LIMIT_STORAGE_URI == "memory://" and self.AUTH_COOKIE_SECURE:
            warnings.warn(
                "SECURITY WARNING: AUTH_RATE_LIMIT_STORAGE_URI is set to 'memory://' "
                "which does not share rate limits across workers. For production "
                "deployments, set AUTH_RATE_LIMIT_STORAGE_URI to a shared backend "
                "like 'redis://localhost:6379'.",
                UserWarning,
                stacklevel=2,
            )

    class Config:
        case_sensitive = True
        env_file = ".env"


settings = Settings()
