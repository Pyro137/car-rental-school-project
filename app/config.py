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


settings = Settings()
