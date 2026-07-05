"""Central application configuration (pydantic-settings, env-driven)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    APP_NAME: str = "AwareX"
    APP_VERSION: str = "1.0.0"
    BACKEND_PORT: int = 8000
    DEBUG: bool = False
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # --- Database ---
    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'awarex.db').as_posix()}"

    # --- LLM ---
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # --- Auth ---
    AUTH_ENABLED: bool = False  # set True to enforce JWT on protected routes
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 12
    ADMIN_EMAIL: str = "admin@example.com"
    ADMIN_PASSWORD: str = "admin1234"

    # --- Notifications ---
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 465
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    ALERT_EMAIL_TO: str = ""
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = "whatsapp:+14155238886"  # Twilio sandbox number
    TWILIO_WHATSAPP_TO: str = ""

    # --- Computer Vision ---
    YOLO_WEIGHTS: str = "yolov8n.pt"
    YOLO_POSE_WEIGHTS: str = "yolov8n-pose.pt"
    ENABLE_POSE_DETECTOR: bool = True  # disable on low-RAM hosts (e.g. Render free tier)
    FIRE_WEIGHTS: str = ""      # optional custom fire/smoke model path
    WEAPON_WEIGHTS: str = ""    # optional custom weapon model path
    DETECTION_CONFIDENCE: float = 0.35
    FRAME_ANALYSIS_INTERVAL: int = 5    # run detectors every Nth frame
    PRIVACY_FACE_BLUR: bool = True

    # --- Threat / incident triggering ---
    THREAT_CONFIG_PATH: str = str(BACKEND_DIR / "config" / "threat_weights.json")
    INCIDENT_THREAT_THRESHOLD: float = 30.0   # score at/above which agents are invoked
    INCIDENT_COOLDOWN_SECONDS: int = 45       # min gap between auto incidents per camera

    # --- Memory ---
    LOITER_SECONDS: float = 60.0
    ABANDONED_SECONDS: float = 30.0
    RUNNING_SPEED_PX_S: float = 250.0
    CROWD_DENSITY_THRESHOLD: int = 8

    # --- Storage ---
    MEDIA_DIR: str = str(BACKEND_DIR / "media")
    DATA_DIR: str = str(BACKEND_DIR / "data")
    CHROMA_DIR: str = str(BACKEND_DIR / "data" / "chroma")
    SOP_DIR: str = str(BACKEND_DIR / "app" / "rag" / "sops")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def snapshots_dir(self) -> Path:
        return Path(self.MEDIA_DIR) / "snapshots"

    @property
    def uploads_dir(self) -> Path:
        return Path(self.MEDIA_DIR) / "uploads"

    @property
    def reports_dir(self) -> Path:
        return Path(self.MEDIA_DIR) / "reports"

    def ensure_dirs(self) -> None:
        for d in (
            Path(self.DATA_DIR),
            self.snapshots_dir,
            self.uploads_dir,
            self.reports_dir,
        ):
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings


settings = get_settings()
