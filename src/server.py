from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Dict, List, TypedDict

from flask import Flask, Response, jsonify, request
from twilio.twiml.voice_response import Gather, VoiceResponse
from groq import Groq

from .config import get_settings
from .scenarios import SCENARIOS, Scenario


class GroqQuotaExhausted(Exception):
    """Raised when Groq API returns rate limit or token/quota exhaustion so we can hang up gracefully."""


app = Flask(__name__)
settings = get_settings()

groq_client: Groq | None = None
if settings.groq_api_key:
    groq_client = Groq(api_key=settings.groq_api_key)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

# Max patient turns per call so the call eventually ends; conversation is otherwise driven by the agent.
MAX_PATIENT_TURNS = 50


class Turn(TypedDict):
    speaker: str  # "patient" or "agent"
    text: str
    timestamp: float


class CallState(TypedDict):
    scenario_id: str
    step_index: int
    turns: List[Turn]


_CALL_STATE: Dict[str, CallState] = {}
_LOCK = threading.Lock()


def _generate_patient_turn_llm(state: CallState, scenario: Scenario) -> str | None:
    """Use an LLM to generate the next patient turn based on the conversation so far."""
    if groq_client is None:
        return None

    turns = state.get("turns", [])
    if not turns:
        return None

    convo_lines = [f"{t['speaker']}: {t['text']}" for t in turns]
    convo_text = "\n".join(convo_lines)

    prompt = (
        "You are the PATIENT in a test call with the clinic's AI. Call goal for this scenario:\n"
        f"{scenario.description}\n\n"
        "Conversation so far (speaker: text):\n"
        f"{convo_text}\n\n"
        "What should the patient say next? One or two natural sentences. Respond to what the agent said; "
        "pursue the goal and, when it fits, be creative to test the AI (edge cases, clarification, multiple asks). "
        "Output ONLY the patient's line—no labels or quotes. If the goal is done and the call should end, output exactly: END_CALL"
    )

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are the PATIENT in a test call with a medical clinic's AI. Your job is to behave as a realistic patient"
                        "Listen first to what the agent says, then reply and carry the conversation forward. "
                        "Pursue the call goal for this scenario (scheduling, reschedule, refill, office hours/insurance, etc.) "
                        "and when it fits, try edge cases: vague requests, changing your mind, asking for clarification, "
                        "multiple questions at once, or unusual phrasings. Provide your details only when asked: "
                        "name is FNU Aakash (spell it out; do not repeat if they spell it wrong), DOB July 4, 2000. "
                        "Keep responses natural and brief."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=0.4,
        )
    except GroqQuotaExhausted:
        raise
    except Exception as e:
        # Groq rate limit / token exhaustion: 429 or message about limit, quota, tokens
        err_msg = (getattr(e, "message", None) or str(e)).lower()
        status = getattr(e, "status_code", None)
        if status == 429 or any(
            x in err_msg for x in ("rate limit", "quota", "tokens", "limit exceeded", "insufficient_quota")
        ):
            raise GroqQuotaExhausted from e
        return None

    content = (response.choices[0].message.content or "").strip()
    if not content:
        return None

    if "END_CALL" in content:
        return ""

    return content


def _get_or_init_call_state(call_sid: str, scenario: Scenario) -> CallState:
    with _LOCK:
        if call_sid not in _CALL_STATE:
            _CALL_STATE[call_sid] = CallState(
                scenario_id=scenario.id,
                step_index=0,
                turns=[],
            )
        return _CALL_STATE[call_sid]


def _append_turn(call_sid: str, speaker: str, text: str) -> None:
    with _LOCK:
        state = _CALL_STATE.get(call_sid)
        if not state:
            return
        state["turns"].append(
            Turn(
                speaker=speaker,
                text=text,
                timestamp=time.time(),
            )
        )


def _save_transcript(call_sid: str) -> None:
    with _LOCK:
        state = _CALL_STATE.pop(call_sid, None)

    if not state:
        return

    scenario = SCENARIOS.get(state["scenario_id"])
    turns = state["turns"]
    # Human-readable conversation: both patient and agent sides in order
    conversation_lines = [
        f"{t['speaker'].capitalize()}: {t['text']}" for t in turns
    ]
    payload = {
        "call_sid": call_sid,
        "scenario_id": state["scenario_id"],
        "scenario_name": scenario.name if scenario else None,
        "scenario_description": scenario.description if scenario else None,
        "turns": turns,
        "conversation": "\n".join(conversation_lines),
    }

    path = TRANSCRIPTS_DIR / f"{call_sid}.json"
    path.write_text(json.dumps(payload, indent=2))


@app.route("/health", methods=["GET"])
def health() -> Response:
    return jsonify({"status": "ok"})


@app.route("/voice/start", methods=["POST", "GET"])
def voice_start() -> Response:
    call_sid = request.values.get("CallSid")
    scenario_id = request.args.get("scenario_id") or request.values.get("scenario_id")

    if not call_sid or not scenario_id:
        resp = VoiceResponse()
        resp.say(
            "Sorry, this test call is not configured correctly. "
            "Please check the application settings and try again.",
            voice="man",
        )
        resp.hangup()
        return Response(str(resp), mimetype="text/xml")

    scenario = SCENARIOS.get(scenario_id)
    if not scenario:
        resp = VoiceResponse()
        resp.say(
            "This scenario identifier is not recognized. Ending the call.",
            voice="man",
        )
        resp.hangup()
        return Response(str(resp), mimetype="text/xml")

    _get_or_init_call_state(call_sid, scenario)

    # Do not speak first: listen to what the agent says, then reply in voice_step.
    resp = VoiceResponse()
    # Short pause so the agent can greet first (e.g. "How can I help you?")
    resp.pause(length=2)
    gather = Gather(
        input="speech",
        timeout=8,
        speech_timeout="auto",
        action=f"/voice/step?scenario_id={scenario.id}",
        method="POST",
    )
    gather.pause(length=8)
    resp.append(gather)
    resp.pause(length=3)
    resp.say("I didn't catch that. I'll try again.", voice="man")

    return Response(str(resp), mimetype="text/xml")


@app.route("/voice/step", methods=["POST"])
def voice_step() -> Response:
    call_sid = request.values.get("CallSid")
    scenario_id = request.args.get("scenario_id") or request.values.get("scenario_id")
    if not call_sid or not scenario_id:
        resp = VoiceResponse()
        resp.hangup()
        return Response(str(resp), mimetype="text/xml")

    scenario = SCENARIOS.get(scenario_id)
    if not scenario:
        resp = VoiceResponse()
        resp.hangup()
        return Response(str(resp), mimetype="text/xml")

    state = _get_or_init_call_state(call_sid, scenario)

    # Log agent reply if Twilio recognized speech
    speech_result = request.values.get("SpeechResult")
    if speech_result:
        _append_turn(call_sid, "agent", speech_result)

    # Generate patient response purely from what the other side has said (no scripted turns).
    try:
        patient_text = _generate_patient_turn_llm(state, scenario)
    except GroqQuotaExhausted:
        resp = VoiceResponse()
        resp.say("I will call you back again later.", voice="man")
        resp.hangup()
        return Response(str(resp), mimetype="text/xml")

    if patient_text == "":
        resp = VoiceResponse()
        resp.say("Thanks for your help today. Goodbye.", voice="man")
        resp.hangup()
        return Response(str(resp), mimetype="text/xml")

    if not patient_text:
        # Fallback when LLM unavailable or no agent input yet: short neutral reply
        patient_text = (
            "I didn't catch that. Could you repeat, please?"
            if state.get("turns")
            else "Hello, I'm calling for help. Can you hear me?"
        )

    _append_turn(call_sid, "patient", patient_text)
    state["step_index"] += 1

    if state["step_index"] >= MAX_PATIENT_TURNS:
        resp = VoiceResponse()
        resp.say("Thanks for your help today. Goodbye.", voice="man")
        resp.hangup()
        return Response(str(resp), mimetype="text/xml")

    resp = VoiceResponse()
    resp.say(patient_text, voice="man")

    gather = Gather(
        input="speech",
        timeout=5,
        speech_timeout="auto",
        action=f"/voice/step?scenario_id={scenario.id}",
        method="POST",
    )
    gather.pause(length=5)
    resp.append(gather)

    return Response(str(resp), mimetype="text/xml")


@app.route("/voice/status", methods=["POST"])
def voice_status() -> Response:
    call_sid = request.values.get("CallSid")
    call_status = request.values.get("CallStatus")

    # Persist transcript when call completes (busy, no-answer, or completed)
    if call_sid and call_status in {"completed", "busy", "no-answer", "failed"}:
        _save_transcript(call_sid)

    return Response("", status=204)


def create_app() -> Flask:
    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=True)

