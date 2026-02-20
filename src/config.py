import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass
class Settings:
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_from_number: str
    pgai_test_number: str
    public_base_url: str
    groq_api_key: str | None = None


def get_settings() -> Settings:
    """Load configuration from environment variables."""
    account_sid = os.environ.get("TWILIO_ACCOUNT_SID", "")
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    from_number = os.environ.get("TWILIO_FROM_NUMBER", "")
    test_number = os.environ.get("PGAI_TEST_NUMBER", "")
    public_base_url = os.environ.get("PUBLIC_BASE_URL", "")
    groq_api_key = os.environ.get("GROQ_API_KEY")

    if not all([account_sid, auth_token, from_number, test_number, public_base_url]):
        missing = []
        if not account_sid:
            missing.append("TWILIO_ACCOUNT_SID")
        if not auth_token:
            missing.append("TWILIO_AUTH_TOKEN")
        if not from_number:
            missing.append("TWILIO_FROM_NUMBER")
        if not test_number:
            missing.append("PGAI_TEST_NUMBER")
        if not public_base_url:
            missing.append("PUBLIC_BASE_URL")
        missing_str = ", ".join(missing)
        raise RuntimeError(f"Missing required environment variables: {missing_str}")

    return Settings(
        twilio_account_sid=account_sid,
        twilio_auth_token=auth_token,
        twilio_from_number=from_number,
        pgai_test_number=test_number,
        public_base_url=public_base_url.rstrip("/"),
        groq_api_key=groq_api_key,
    )

