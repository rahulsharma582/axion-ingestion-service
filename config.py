"""Environment-based settings for the Axion ingestion service."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

# Load a local .env for development. Production should inject environment variables.
load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Runtime configuration; secrets are never supplied as source-code defaults."""

    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    CORS_ORIGINS: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:3000,http://localhost:5173",
            ).split(",")
            if origin.strip()
        ]
    )


settings = Settings()
