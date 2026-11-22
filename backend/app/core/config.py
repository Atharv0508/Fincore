from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    app_env: str = "development"
    database_url: str
    redis_url: str
    jwt_secret: str
    encryption_key: str
    google_client_id: str
    frontend_origin: str = "http://localhost:5173"
    access_token_expire_minutes: int = 60


settings = Settings()  # type: ignore[call-arg]
