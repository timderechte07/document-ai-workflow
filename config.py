"""Configuration settings for the document AI pipeline."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from the project root (same folder as this file)
load_dotenv(Path(__file__).parent / ".env")

OPENAI_API_KEY = os.environ.get("OPEN_AI_TOKEN", "")

@dataclass
class Config:
    """Application configuration."""

    # OpenAI settings
    openai_api_key: str = OPENAI_API_KEY
    model: str = "gpt-4o-mini"
    max_tokens: int = 2048
    temperature: float = 0.2

    # Processing settings
    max_file_size_mb: int = 50
    supported_extensions: tuple = (".pdf", ".txt", ".md", ".text")

    # PDF report settings
    report_font_size_title: int = 20
    report_font_size_heading: int = 14
    report_font_size_body: int = 11
    report_margin: int = 40

    def validate(self) -> None:
        """Validate that required settings are present."""
        if not self.openai_api_key:
            raise ValueError(
                "OPEN_AI_TOKEN is not set. "
                "Please add it to your .env file or set it as an environment variable."
            )


# Global config instance
config = Config()
