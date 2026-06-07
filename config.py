import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Centralized configuration loaded from .env file."""

    APOLLO_API_KEY: str = os.getenv("APOLLO_API_KEY", "")
    PROSPEO_API_KEY: str = os.getenv("PROSPEO_API_KEY", "")
    EAZYREACH_AUTH_TOKEN: str = os.getenv("EAZYREACH_AUTH_TOKEN", "")
    BREVO_API_KEY: str = os.getenv("BREVO_API_KEY", "")
    SENDER_EMAIL: str = os.getenv("SENDER_EMAIL", "hello@jasilkp.me")
    SENDER_NAME: str = os.getenv("SENDER_NAME", "Jasil")

    # API Base URLs
    APOLLO_BASE_URL = "https://api.apollo.io"
    PROSPEO_BASE_URL = "https://api.prospeo.io"
    EAZYREACH_BASE_URL = "https://db.vocallabs.ai"
    BREVO_BASE_URL = "https://api.brevo.com/v3"

    @classmethod
    def validate(cls) -> list[str]:
        """Return list of missing keys (empty list = all good)."""
        missing = []
        if not cls.APOLLO_API_KEY:
            missing.append("APOLLO_API_KEY")
        if not cls.PROSPEO_API_KEY:
            missing.append("PROSPEO_API_KEY")
        if not cls.EAZYREACH_AUTH_TOKEN:
            missing.append("EAZYREACH_AUTH_TOKEN")
        if not cls.BREVO_API_KEY:
            missing.append("BREVO_API_KEY")
        if not cls.SENDER_EMAIL:
            missing.append("SENDER_EMAIL")
        return missing
