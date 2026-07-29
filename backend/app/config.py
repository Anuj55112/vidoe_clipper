import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env files
load_dotenv(dotenv_path=BASE_DIR / ".env")
load_dotenv(dotenv_path=BASE_DIR.parent / ".env")

DB_PATH = BASE_DIR / "scrollstop.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

# Default output folder for projects
DEFAULT_OUTPUT_FOLDER = Path.home() / "Movies" / "ScrollStopAI"

class AppConfig:
    def __init__(self, db_session=None):
        self.db_session = db_session

    def get_setting(self, key: str, default: str) -> str:
        """Fetch setting from DB if available, otherwise check environment variables or return default."""
        if self.db_session:
            try:
                from app.models import Setting
                setting = self.db_session.query(Setting).filter(Setting.key == key).first()
                if setting:
                    return setting.value
            except Exception:
                pass
        
        # Fallback to env variables
        env_key = f"SCROLLSTOP_{key.upper()}"
        return os.getenv(env_key, default)

    @property
    def openai_api_key(self) -> Optional[str]:
        return self.get_setting("openai_api_key", os.getenv("OPENAI_API_KEY", ""))

    @property
    def gemini_api_key(self) -> Optional[str]:
        return self.get_setting("gemini_api_key", os.getenv("GEMINI_API_KEY", ""))

    @property
    def gemini_api_key_secondary(self) -> Optional[str]:
        return self.get_setting("gemini_api_key_secondary", os.getenv("GEMINI_API_KEY_SECONDARY", ""))

    @property
    def openrouter_api_key(self) -> Optional[str]:
        return self.get_setting("openrouter_api_key", os.getenv("OPENROUTER_API_KEY", ""))

    @property
    def output_folder(self) -> Path:
        folder_str = self.get_setting("output_folder", str(DEFAULT_OUTPUT_FOLDER))
        if not folder_str or not folder_str.strip():
            folder_str = str(DEFAULT_OUTPUT_FOLDER)
        folder_path = Path(folder_str)
        folder_path.mkdir(parents=True, exist_ok=True)
        return folder_path

    @property
    def default_clip_length(self) -> int:
        return int(self.get_setting("default_clip_length", "30"))

    @property
    def default_caption_style(self) -> str:
        return self.get_setting("default_caption_style", "Alex Hormozi")

    @property
    def default_export_quality(self) -> str:
        return self.get_setting("default_export_quality", "1080p")

    @property
    def hardware_acceleration(self) -> str:
        # Can be 'cpu', 'gpu' (mps on mac, cuda on windows/linux) or 'auto'
        return self.get_setting("hardware_acceleration", "auto")

    @property
    def whisper_model(self) -> str:
        return self.get_setting("whisper_model", "base")

    @property
    def transcription_language(self) -> str:
        # Can be 'auto', 'en', 'hi', 'ur', etc.
        return self.get_setting("transcription_language", "auto")

    @property
    def only_best_viral_clips(self) -> bool:
        return self.get_setting("only_best_viral_clips", "true").lower() == "true"

    @property
    def max_clips_per_project(self) -> int:
        return int(self.get_setting("max_clips_per_project", "15"))

    @property
    def min_virality_score(self) -> float:
        return float(self.get_setting("min_virality_score", "80.0"))

    @property
    def pause_until_time(self) -> str:
        return self.get_setting("pause_until_time", "")
