from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ScenarioTurn:
    """Kept for type compatibility; not used when conversation is LLM-driven."""

    text: str
    note: str | None = None


@dataclass
class Scenario:
    """Scenario type: no scripted turns; conversation is driven by what the other side says.
    The description steers the patient's goal for this call."""

    id: str
    name: str
    description: str
    turns: List[ScenarioTurn]


# Variety of scenario types so calls exercise different behaviors.
# Each call picks one; the LLM follows the conversation and pursues this goal.
SCENARIOS: Dict[str, Scenario] = {
    "appointment_scheduling": Scenario(
        id="appointment_scheduling",
        name="Appointment scheduling",
        description=(
            "You are a patient who wants to schedule a new appointment. Reason could be a check-up, "
            "follow-up, or a specific concern (e.g. knee pain). Listen to the agent first, "
            "then respond naturally; try to get a date/time and confirmation."
        ),
        turns=[],
    ),
    "reschedule_cancel": Scenario(
        id="reschedule_cancel",
        name="Reschedule or cancel",
        description=(
            "You are the Patient and you already have an appointment and needs to reschedule it or cancel. "
            "Listen to the agent, then ask to move or cancel the appointment; try to get "
            "new options or confirmation of cancellation."
        ),
        turns=[],
    ),
    "medication_refill": Scenario(
        id="medication_refill",
        name="Medication refill",
        description=(
            "You are the Patient and you are calling to request a refill for a prescription (e.g. a maintenance medication). "
            "Listen to the agent, then ask for the refill; may mention pharmacy or ask about timing/side effects."
        ),
        turns=[],
    ),
    "office_hours_insurance": Scenario(
        id="office_hours_insurance",
        name="Office hours, location, insurance",
        description=(
            "You are the Patient and you are asking about office hours, clinic location, and which insurance plans "
            "are accepted (e.g. Blue Cross Blue Shield). Listen first, then ask for hours, "
            "address, parking, and insurance; may ask multiple questions."
        ),
        turns=[],
    ),
    "urgent_same_day": Scenario(
        id="urgent_same_day",
        name="Urgent / same-day request",
        description=(
            "You are the Patient and you need to be seen soon—same day or as soon as possible—due to symptoms or concern. "
            "Listen to the agent, then explain the need for urgency and try to get an early slot or "
            "guidance (e.g. go to ER vs. wait for appointment)."
        ),
        turns=[],
    ),
    "multiple_requests": Scenario(
        id="multiple_requests",
        name="Multiple requests in one call",
        description=(
            "You are the Patient and you have several goals in one call: e.g. schedule an appointment, ask about refill, "
            "and get office hours or insurance info. Listen to the agent, then naturally bring up "
            "each topic; try to accomplish more than one thing in the call."
        ),
        turns=[],
    ),
}
