from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    github_token: str = ""
    llm_api_key: str = ""
    model_name: str = "gpt-4o-mini"      # set to your provider's model
    model_provider: str = "openai"       # openai | anthropic | google_genai
    max_attempts: int = 2
    max_diff_chars: int = 60_000

settings = Settings()