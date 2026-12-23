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
    cookie_secure: bool = False          # True in production (HTTPS)
    member_session_hours: int = 168
    admin_session_hours: int = 8
    cors_origins: str = "http://localhost:5173"
    default_region: str = "IN"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

settings = Settings()