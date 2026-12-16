import os
import secrets
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration loaded from environment variables."""

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///service_tickets.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_hex(32)
    SECRET_KEY = JWT_SECRET_KEY
    JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", "24"))
    MASTER_ADMIN_NAME = os.getenv("MASTER_ADMIN_NAME", "Master Admin")
    MASTER_ADMIN_EMAIL = os.getenv("MASTER_ADMIN_EMAIL", "")
    MASTER_ADMIN_PASSWORD = os.getenv("MASTER_ADMIN_PASSWORD", "")
    MAX_CONTENT_LENGTH = 1024 * 1024  # 1 MB request payload limit
    JSON_SORT_KEYS = False
