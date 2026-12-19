from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "retailku_pos"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()