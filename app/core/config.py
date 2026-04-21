from pydantic_settings import BaseSettings
from typing import List
import json


class Settings(BaseSettings):
    # ================== MongoDB ==================
    mongodb_url: str
    database_name: str

    # ================== JWT ==================
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # ================== App ==================
    app_name: str = "Health Backend"
    debug: bool = True
    cors_origins: str

    # ================== Email (SMTP) ==================
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str
    smtp_password: str
    smtp_from_email: str
    smtp_from_name: str = "Health App"

    # ================== Frontend ==================
    frontend_url: str = "http://localhost:3000"

    # ================== Helpers ==================
    @property
    def cors_origins_list(self) -> List[str]:
        return json.loads(self.cors_origins)

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()