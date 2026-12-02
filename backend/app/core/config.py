from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DevReplay AI"
    app_env: str = "development"
    database_url: str = "sqlite:///./devreplay.db"
    jwt_secret_key: str = "change-me-before-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    cors_origins: list[str] = ["http://localhost:5173"]
    llm_api_key: str | None = None
    llm_base_url: str | None = None
    llm_model: str = "gpt-4o-mini"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    frontend_base_url: str = "http://localhost:5173"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str) and not value.strip().startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.app_env.lower() == "production":
            if len(self.jwt_secret_key) < 32 or self.jwt_secret_key == "change-me-before-production":
                raise ValueError("Production requires a JWT_SECRET_KEY with at least 32 characters")
            if not self.smtp_host or not self.smtp_from_email:
                raise ValueError("Production password reset requires SMTP_HOST and SMTP_FROM_EMAIL")
            if any("localhost" in origin for origin in self.cors_origins):
                raise ValueError("Production CORS_ORIGINS must not include localhost")
            if "devreplay:devreplay@" in self.database_url:
                raise ValueError("Production DATABASE_URL must not use the development database credentials")
        return self


settings = Settings()
