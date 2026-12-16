from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str
    # Without a key the recommendation page uses the cheapest-cars fallback.
    llm_api_key: str | None = None
    # Any OpenAI-compatible API works; the defaults are Groq's free tier.
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "openai/gpt-oss-120b"

    # Hosts such as Render hand out "postgresql://..." URLs, which SQLAlchemy would open with
    # psycopg2. We only install psycopg 3, so the driver name is added here.
    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, value: str) -> str:
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value


settings = Settings()
