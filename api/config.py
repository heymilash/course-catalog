from typing import Literal
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str
    secret_key: str = Field(min_length=32)
    access_token_minutes: int = 15
    sql_echo: bool = False
    graphql_introspection: bool = True
    frontend_origin: str = "http://localhost:3000"
    video_dir: str = "/data/videos"
    video_persist_postgres: bool = False
    max_video_mb: int = Field(default=50, ge=1)
    env: Literal["development", "production"] = "development"
    ai_mode: Literal["mock", "live"] = "mock"
    openai_api_key: str = ""
    openai_model: str = ""
    openai_embedding_model: str = ""
    embedding_dimensions: int = Field(default=128, ge=1)
    search_min_score: float = Field(default=0.2, ge=-1, le=1)

    @field_validator("database_url", mode="before")
    @classmethod
    def use_psycopg_driver(cls, value):
        if isinstance(value, str):
            for prefix in ("postgres://", "postgresql://"):
                if value.startswith(prefix):
                    return "postgresql+psycopg://" + value[len(prefix):]
        return value


settings = Settings()
