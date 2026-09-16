from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Postgres by default. Works with any free Postgres host (Neon, Supabase,
    # Render, Railway) as long as DATABASE_URL is set at deploy time.
    # Format: postgresql+asyncpg://user:password@host:5432/dbname
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/tododb"

    secret_key: str = "change-this-to-a-long-random-string-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    cors_origins: str = "*"  # comma-separated list in production, e.g. "https://myapp.com"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
