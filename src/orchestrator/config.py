# src/orchestrator/config.py
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    PROJECT_NAME: str = "AI Development Orchestrator"

    # LLM Configuration
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_BASE_URL: str = os.getenv(
        "GEMINI_BASE_URL",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Run/Workspace configuration
    RUNS_DIR: str = os.getenv("RUNS_DIR", "output")

    # Guardrail policy configuration
    GUARDRAIL_MODE: str = os.getenv("GUARDRAIL_MODE", "hard_block")  # warn|soft_block|hard_block
    MAX_FILES_TOUCHED: int = int(os.getenv("MAX_FILES_TOUCHED", "25"))
    MAX_LOC_DELTA: int = int(os.getenv("MAX_LOC_DELTA", "800"))

    # Quality thresholds
    MIN_COVERAGE: float = float(os.getenv("MIN_COVERAGE", "80"))
    MIN_PYLINT_SCORE: float = float(os.getenv("MIN_PYLINT_SCORE", "8"))

    # Retry / pipeline
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Default project type for project generation mode
    DEFAULT_PROJECT_TYPE: str = os.getenv("DEFAULT_PROJECT_TYPE", "library")

    @classmethod
    def validate(cls):
        if not cls.GEMINI_API_KEY:
            from .exceptions import ConfigurationError
            raise ConfigurationError("GEMINI_API_KEY not found in environment variables.")


settings = Settings()
