"""
Configuration management via .env file and environment variables.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str
    openai_model: str = "gpt-5-mini"

    # --- Screenshot / OCR ingestion settings ---
    screenshot_folder: str = "news_screenshots"
    processed_log_path: str = "news_screenshots/.processed.json"
    ocr_engine_preference: str = "paddleocr,easyocr,tesseract"
    supported_image_extensions: str = ".png,.jpg,.jpeg,.webp"

    # --- OneDrive team upload folder ---
    onedrive_enabled: bool = False
    onedrive_tenant_id: str = ""
    onedrive_client_id: str = ""
    onedrive_client_secret: str = ""
    onedrive_shared_folder_link: str = ""

    # --- Email sharing (new) ---
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "AI Intelligence Daily"
    base_url: str = "http://localhost:8000"  # used to build the /article/{id} link in emails

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Convenience derived lists
SUPPORTED_EXTENSIONS = tuple(
    e.strip().lower() for e in settings.supported_image_extensions.split(",") if e.strip()
)
OCR_ENGINE_ORDER = [
    e.strip().lower() for e in settings.ocr_engine_preference.split(",") if e.strip()
]