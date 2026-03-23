import os
from pathlib import Path

from dotenv import load_dotenv

REQUIRED_VARS = [
    "COINGECKO_API_KEY",
    "AGENTKIT_PRIVATE_KEY",
    "BASE_SEPOLIA_RPC_URL",
    "SESSION_SPENDING_CAP_USD",
    "ADMIN_API_KEY",
]


def load_env() -> None:
    """Load environment variables from a backend .env file if present."""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)


def validate_required_env() -> dict[str, str]:
    """Validate required environment variables and return them as a dict."""
    load_env()
    missing = [key for key in REQUIRED_VARS if not os.getenv(key)]
    if missing:
        missing_str = ", ".join(missing)
        raise ValueError(
            f"Missing required environment variables: {missing_str}. "
            "Check your backend/.env file."
        )
    return {key: os.getenv(key, "") for key in REQUIRED_VARS}


def get_env() -> dict[str, str]:
    """Return validated required environment variables as a dict."""
    return validate_required_env()


def get_optional(key: str, default: str | None = None) -> str | None:
    """Fetch an optional environment variable."""
    load_env()
    return os.getenv(key, default)
