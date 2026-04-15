from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and .env file.

    Extend with additional fields for features like rate limiting, CORS origins,
    or external service URLs as the project grows.
    """

    firebase_service_account_path: str = "./firebase-service-account.json"
    firebase_storage_bucket: str = ""
    firebase_web_api_key: str = ""

    class Config:
        env_file = ".env"


settings = Settings()