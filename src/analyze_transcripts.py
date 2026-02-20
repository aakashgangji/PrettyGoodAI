from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from groq import Groq

# Handle both module import and direct execution
try:
    from .config import get_settings
except ImportError:
    # If running directly, add parent directory to path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.config import get_settings


ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPTS_DIR = ROOT / "data" / "transcripts"
BUG_REPORT_PATH = ROOT / "bug_report.md"


def load_transcripts() -> List[Dict[str, Any]]:
    transcripts: List[Dict[str, Any]] = []
    if not TRANSCRIPTS_DIR.exists():
        return transcripts

    for path in sorted(TRANSCRIPTS_DIR.glob("*.json")):
        try:
            transcripts.append(json.loads(path.read_text()))
        except Exception as exc:  # noqa: BLE001
            print(f"Failed to load {path}: {exc}")
    return transcripts


def summarize_with_llm(client: Groq, transcripts: List[Dict[str, Any]]) -> str:
    """Ask the LLM to analyze transcripts and surface bugs."""
    if not transcripts:
        return "# Bug Report\n\nNo transcripts found. Run calls before analyzing.\n"

    # Keep prompt compact by including only the essentials for each call.
    conversations = []
    for t in transcripts:
        turns_str = "\n".join(f"{turn['speaker']}: {turn['text']}" for turn in t.get("turns", []))
        conversations.append(
            f"Call SID: {t.get('call_sid', 'unknown')}\n"
            f"Scenario: {t.get('scenario_id')} - {t.get('scenario_name')}\n"
            f"Conversation:\n{turns_str}\n"
        )

    joined = "\n\n---\n\n".join(conversations)

    prompt = (
        "You are reviewing transcripts of phone calls between a patient and a medical clinic's AI scheduling agent. "
        "Your goal is to **document every meaningful issue** in the AI agent's behavior.\n\n"
        "Document issues in these categories (use the exact headings):\n"
        "- **Incorrect responses**: Wrong or inaccurate information given by the agent; unsafe or misleading statements.\n"
        "- **Hallucinations**: Made-up details, false claims, irrelevant statements (e.g. 'You got the sky'), or invented facts.\n"
        "- **Failures to understand**: Ignoring the patient's request, answering the wrong question, or failing to complete the user's goal (e.g. not scheduling/rescheduling when requested).\n"
        "- **Awkward phrasing**: Confusing, repetitive, unnatural, or unprofessional language that hurts clarity or trust.\n\n"
        "Be concrete and specific; quote short snippets from the transcript when helpful. "
        "If a call went well overall, briefly say so. Include Call SID and scenario when citing an issue.\n\n"
        "Here are the transcripts:\n\n"
        f"{joined}\n\n"
        "Produce a markdown bug report with this exact structure:\n"
        "1. **Overall summary** – Brief summary across all calls and how often each issue type appears.\n"
        "2. **Issues by category** – For each category (Incorrect responses, Hallucinations, Failures to understand, Awkward phrasing), list the issues found with call SID and a short quote or description. Use subsections (e.g. '### Incorrect responses'). If none in a category, say 'None identified.'\n"
        "3. **Per-call findings** – Grouped by Call SID; for each call summarize what went wrong (and what went right if applicable), tagging issue types.\n"
        "4. **Critical issues to fix first** – A short prioritized list of the most important fixes.\n"
    )

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are an expert QA analyst for medical voice assistants.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.3,
    )

    return response.choices[0].message.content


def main() -> None:
    settings = get_settings()
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not set; cannot run automated analysis.")

    transcripts = load_transcripts()
    client = Groq(api_key=settings.groq_api_key)

    print(f"Loaded {len(transcripts)} transcript(s). Sending to Groq for analysis...")
    report_md = summarize_with_llm(client, transcripts)

    BUG_REPORT_PATH.write_text(report_md)
    print(f"Wrote bug report to {BUG_REPORT_PATH}")


if __name__ == "__main__":
    main()

