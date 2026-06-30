from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # KI
    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "mistral:7b"
    ollama_embed_model: str = "nomic-embed-text"

    # Pfade
    obsidian_vault_path: str = ""
    data_dir: str = "./data"

    # Standort
    home_city: str = "Imst"
    home_lat: float = 47.2456
    home_lon: float = 10.7394
    openweather_api_key: str = ""

    # iCloud CalDAV (Kalender + Erinnerungen)
    icloud_username: str = ""
    icloud_app_password: str = ""

    # E-Mail
    email_imap_host: str = "imap.mail.me.com"
    email_imap_port: int = 993
    email_smtp_host: str = "smtp.mail.me.com"
    email_smtp_port: int = 587
    email_username: str = ""
    email_app_password: str = ""

    # Telegram
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    # Signal
    signal_cli_path: str = "/usr/local/bin/signal-cli"
    signal_phone_number: str = ""

    # Zeitplan
    daily_briefing_hour: int = 7
    daily_briefing_minute: int = 0
    evening_journal_hour: int = 21
    evening_journal_minute: int = 0
    weekly_review_day: str = "sun"
    weekly_review_hour: int = 18

    # Feature-Flags
    enable_obsidian: bool = True
    enable_apple_calendar: bool = True
    enable_apple_reminders: bool = True
    enable_apple_notes: bool = True
    enable_apple_music: bool = False
    enable_email: bool = False
    enable_telegram: bool = False
    enable_signal: bool = False
    enable_whatsapp: bool = False
    enable_transport: bool = True
    enable_weather: bool = False
    enable_daily_briefing: bool = True
    enable_weekly_review: bool = True
    enable_journal: bool = True
    enable_contacts: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def data_path(self) -> Path:
        return Path(self.data_dir)

    @property
    def chroma_path(self) -> Path:
        return self.data_path / "chroma"

    @property
    def db_path(self) -> Path:
        return self.data_path / "grandscherbn.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"


settings = Settings()
