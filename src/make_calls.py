from __future__ import annotations

import random
import sys
from pathlib import Path
from typing import Iterable

from twilio.rest import Client

# Handle both module import and direct execution
try:
    from .config import get_settings
    from .scenarios import SCENARIOS
except ImportError:
    # If running directly, add parent directory to path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.config import get_settings
    from src.scenarios import SCENARIOS


def iter_scenario_ids() -> Iterable[str]:
    """Yield one scenario ID per run, chosen at random for variety across calls."""
    ids = list(SCENARIOS.keys())
    yield random.choice(ids)


def main() -> None:
    settings = get_settings()
    
    # Validate that TWILIO_FROM_NUMBER is not a placeholder
    placeholder_patterns = ["XXXXXXXXXX", "9999999999", "1234567890", "0000000000"]
    if any(pattern in settings.twilio_from_number for pattern in placeholder_patterns):
        raise ValueError(
            f"TWILIO_FROM_NUMBER appears to be a placeholder: {settings.twilio_from_number}\n"
            "Please set TWILIO_FROM_NUMBER to a real Twilio phone number you've purchased.\n"
            "Get one from: https://console.twilio.com/us1/develop/phone-numbers/manage/search"
        )
    
    client = Client(settings.twilio_account_sid, settings.twilio_auth_token)

    base_url = settings.public_base_url
    start_url = f"{base_url}/voice/start"
    status_url = f"{base_url}/voice/status"

    for scenario_id in iter_scenario_ids():
        scenario = SCENARIOS[scenario_id]
        print(f"Placing one call — scenario: {scenario_id} ({scenario.name})")

        try:
            call = client.calls.create(
                to=settings.pgai_test_number,
                from_=settings.twilio_from_number,
                url=f"{start_url}?scenario_id={scenario_id}",
                status_callback=status_url,
                status_callback_method="POST",
                status_callback_event=["completed", "busy", "no-answer", "failed"],
            )

            print(f"  Created call SID: {call.sid}")
        except Exception as e:
            error_msg = str(e)
            if "not yet verified" in error_msg or "not verified" in error_msg:
                print(f"  ❌ ERROR: {error_msg}")
                print(f"\n  Your TWILIO_FROM_NUMBER ({settings.twilio_from_number}) is not verified/purchased.")
                print("  Please purchase a Twilio phone number from:")
                print("  https://console.twilio.com/us1/develop/phone-numbers/manage/search")
                raise
            else:
                raise


if __name__ == "__main__":
    main()

