from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    test_database_url: str
    secret_key: str
    gym_name: str = "My Gym"
    grace_days: int = 0
    admin_email: str = ""
    timezone: str = "Asia/Kolkata"

settings = Settings()