"""
Application settings module.

Loads configuration from environment variables and ``.env`` file
using Pydantic Settings. All sensitive data (secrets, API keys, etc.)
is stored in ``.env`` and never committed to the codebase.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """
    Application configuration loaded from environment variables.

    :param DB_URL: Async database connection URL.
    :param JWT_SECRET: Secret key for signing JWT tokens.
    :param JWT_ALGORITHM: Algorithm used for JWT encoding (default: HS256).
    :param JWT_EXPIRATION_TIME: Access token lifetime in seconds (default: 3600).
    :param REDIS_URL: Redis connection URL for caching.
    :param MAIL_USERNAME: SMTP username for sending emails.
    :param MAIL_PASSWORD: SMTP password.
    :param MAIL_FROM: Sender email address.
    :param MAIL_PORT: SMTP port (default: 465).
    :param MAIL_SERVER: SMTP server hostname.
    :param MAIL_FROM_NAME: Display name for the sender.
    :param CLOUDINARY_NAME: Cloudinary cloud name.
    :param CLOUDINARY_API_KEY: Cloudinary API key.
    :param CLOUDINARY_API_SECRET: Cloudinary API secret.
    """
    DB_URL: str
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_TIME: int = 3600
    REDIS_URL: str = "redis://localhost:6379/0"
    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_FROM: str
    MAIL_PORT: int = 465
    MAIL_SERVER: str
    MAIL_FROM_NAME: str = "Contacts App"
    CLOUDINARY_NAME: str
    CLOUDINARY_API_KEY: str
    CLOUDINARY_API_SECRET: str
    model_config = SettingsConfigDict(
        extra="ignore", env_file=".env", env_file_encoding="utf-8", case_sensitive=True
    )

settings = Settings()