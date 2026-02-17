from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DEMO_", env_file=".env", extra="ignore")
    db_dsn: str = "postgresql://demo:demo_pwd@127.0.0.1:5432/demo_ka"

settings = Settings()
