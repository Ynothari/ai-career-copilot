import os
from pathlib import Path

from dotenv import load_dotenv

# Force load .env from backend folder
env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=env_path)

AI_PROVIDER = os.getenv("AI_PROVIDER", "openai")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

print("Using provider:", AI_PROVIDER)
print("OpenAI key:", "Loaded" if OPENAI_API_KEY else "Missing")

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(env_path), extra="ignore")

    AI_PROVIDER: str = "openai"  # openai | anthropic | openrouter
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    ANTHROPIC_API_KEY: str | None = None
    OPENROUTER_API_KEY: str | None = None

    MAX_UPLOAD_MB: int = 5
    LOG_LEVEL: str = "INFO"

    CORS_ALLOW_ORIGINS: list[str] = ["http://localhost:8501", "http://127.0.0.1:8501"]


settings = Settings()

