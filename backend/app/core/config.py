from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "Autonomous Urban Intelligence"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    ACTIVE_CITY_CONFIG: str = "config/city_chandigarh.yaml"

    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "urban_intelligence"
    POSTGRES_USER: str = "ashish"
    POSTGRES_PASSWORD: str = ""
    DATABASE_URL: str = "postgresql+psycopg2://ashish@localhost:5432/urban_intelligence"

    BACKEND_HOST: str = "127.0.0.1"
    BACKEND_PORT: int = 8000
    BACKEND_BASE_URL: str = "http://127.0.0.1:8000"

    OPEN_METEO_BASE_URL: str = "https://api.open-meteo.com/v1"
    OPENAQ_API_KEY: str = ""
    OPENAQ_BASE_URL: str = "https://api.openaq.org/v3"
    OVERPASS_BASE_URL: str = "https://overpass-api.de/api/interpreter"

    WEATHER_POLL_INTERVAL_SEC: int = 900
    AIR_QUALITY_POLL_INTERVAL_SEC: int = 900
    SIMULATION_STEP_INTERVAL_SEC: int = 5

    SUMO_HOME: str = "/opt/homebrew/opt/sumo/share/sumo"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def load_city_config(self) -> Dict[str, Any]:
        config_path = PROJECT_ROOT / self.ACTIVE_CITY_CONFIG
        if not config_path.exists():
            raise FileNotFoundError(f"City configuration file not found: {config_path}")
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)


@lru_cache()
def get_settings() -> Settings:
    return Settings()
