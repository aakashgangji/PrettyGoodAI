from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class ScenarioTurn:
    """One scripted patient turn (kept for type compatibility; not used when conversation is LLM-driven)."""

    text: str
    note: str | None = None


@dataclass
class Scenario:
    """Minimal scenario: no scripted turns; conversation is driven by what the other side says."""

    id: str
    name: str
    description: str
    turns: List[ScenarioTurn]


# Single scenario: follow the conversation from what the agent says. No hardcoded script.
SCENARIOS: Dict[str, Scenario] = {
    "conversation": Scenario(
        id="conversation",
        name="Conversation",
        description="Free-form call; patient listens and responds to whatever the agent says.",
        turns=[],
    ),
}
