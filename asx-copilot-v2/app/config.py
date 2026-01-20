from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_TZ: str = "Australia/Sydney"

    DATABASE_URL: str = "sqlite:///./asx_copilot.db"

    EODHD_API_KEY: str
    EODHD_BASE_URL: str = "https://eodhd.com/api"

    SMTP_HOST: str
    SMTP_PORT: int = 587
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    EMAIL_FROM: str
    EMAIL_TO: str

    POLL_MINUTES: int = 5
    DAILY_BRIEF_HOUR: int = 16
    DAILY_BRIEF_MINUTE: int = 35

settings = Settings()
