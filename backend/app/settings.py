from pathlib import Path
from secrets import token_urlsafe
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / ".runtime"
DATA.mkdir(exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    environment: Literal["development", "production"] = "development"
    secret_key: str = ""
    database_url: str = "sqlite:///" + str(DATA / "drishti_ai.db")
    bucket: str = ""
    s3_endpoint: str = ""
    origins: str = ""
    pack_file: str = "water.json"
    speech: Literal["whisper", "sarvam", "off"] = "whisper"
    whisper_model: str = "tiny"
    whisper_device: str = "cpu"
    sarvam_api_key: str = ""
    sarvam_model: str = "saaras:v3"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    min_focus: float = 50
    min_contrast: float = 16
    min_light: int = 35
    max_light: int = 240
    min_width: int = 400
    retention_days: int = 90
    sarvam_usd_per_minute: float | None = None
    gemini_usd_per_million_in: float | None = None
    gemini_usd_per_million_out: float | None = None


cfg = Settings()
demo = cfg.environment == "development"
if not demo and len(cfg.secret_key) < 32:
    raise RuntimeError("Set a long random SECRET_KEY")
if not cfg.secret_key:
    cfg.secret_key = token_urlsafe(48)
