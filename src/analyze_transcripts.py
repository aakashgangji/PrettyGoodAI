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


def list_transcript_files() -> List[Path]:
    """Return sorted list of transcript JSON paths."""
    if not TRANSCRIPTS_DIR.exists():
        return []
    return sorted(TRANSCRIPTS_DIR.glob("*.json"))


def load_transcript(path: Path) -> Dict[str, Any] | None:
    """Load a single transcript from path."""
    try:
        return json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001
        print(f"Failed to load {path}: {exc}")
        return None


def summarize_with_llm(client: Groq, transcript: Dict[str, Any]) -> str:
    """Ask the LLM to analyze one transcript and surface bugs."""
    turns_str = "\n".join(
        f"{turn['speaker']}: {turn['text']}" for turn in transcript.get("turns", [])
    )
    conversation = (
        f"Call SID: {transcript.get('call_sid', 'unknown')}\n"
        f"Scenario: {transcript.get('scenario_id')} - {transcript.get('scenario_name')}\n"
        f"Conversation:\n{turns_str}\n"
    )

    prompt = (
        "You are reviewing a transcript of a phone call between a patient and a medical clinic's AI scheduling agent. "
        "Your goal is to **document every meaningful issue** in the AI agent's behavior.\n\n"
        "Document issues in these categories (use the exact headings):\n"
        "- **Incorrect responses**: Wrong or inaccurate information given by the agent; unsafe or misleading statements.\n"
        "- **Hallucinations**: Made-up details, false claims, irrelevant statements (e.g. 'You got the sky'), or invented facts.\n"
        "- **Failures to understand**: Ignoring the patient's request, answering the wrong question, or failing to complete the user's goal (e.g. not scheduling/rescheduling when requested).\n"
        "- **Awkward phrasing**: Confusing, repetitive, unnatural, or unprofessional language that hurts clarity or trust.\n\n"
        "Be concrete and specific; quote short snippets from the transcript when helpful. "
        "If the call went well overall, briefly say so.\n\n"
        "Transcript:\n\n"
        f"{conversation}\n\n"
        "Produce a markdown bug report with this exact structure:\n"
        "1. **Summary** – Brief summary of this call and the main issues (if any).\n"
        "2. **Issues by category** – For each category (Incorrect responses, Hallucinations, Failures to understand, Awkward phrasing), list the issues found with a short quote or description. Use subsections (e.g. '### Incorrect responses'). If none in a category, say 'None identified.'\n"
        "3. **Critical issues to fix first** – A short prioritized list of the most important fixes for this call.\n"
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

    paths = list_transcript_files()
    if not paths:
        print("No transcripts found in data/transcripts/. Run calls before analyzing.")
        return

    print("Select a transcript to analyze:\n")
    for i, path in enumerate(paths, start=1):
        try:
            t = json.loads(path.read_text())
            scenario = t.get("scenario_name") or t.get("scenario_id") or "—"
            print(f"  {i}. {path.name}  ({scenario})")
        except Exception:
            print(f"  {i}. {path.name}")
    print()

    while True:
        choice = input("Enter number (or q to quit): ").strip().lower()
        if choice == "q":
            return
        try:
            idx = int(choice)
            if 1 <= idx <= len(paths):
                break
        except ValueError:
            pass
        print("Invalid choice. Enter a number from the list or q to quit.")

    selected_path = paths[idx - 1]
    transcript = load_transcript(selected_path)
    if not transcript:
        print("Could not load selected transcript.")
        return

    client = Groq(api_key=settings.groq_api_key)
    print(f"Analyzing {selected_path.name}...")
    report_md = summarize_with_llm(client, transcript)

    BUG_REPORT_PATH.write_text(report_md)
    print(f"Wrote bug report to {BUG_REPORT_PATH}")


if __name__ == "__main__":
    main()

