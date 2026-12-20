from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    app_env: str = "development"
    database_url: str
    jwt_secret: str
    encryption_key: str
    google_client_id: str
    frontend_origin: str = "http://localhost:5173"
    access_token_expire_minutes: int = 60
    llm_base_url: str = "https://api.x.ai/v1"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 60.0
    sync_interval_minutes: int = 15
    resend_api_key: str | None = None
    email_from: str = "FinCore <noreply@fin-core.live>"
    app_base_url: str = "http://localhost:5173"  # used for links in emails


settings = Settings()  # type: ignore[call-arg]
