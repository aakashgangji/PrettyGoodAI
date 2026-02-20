## Architecture Overview

This project implements an **automated patient voice bot** that calls Pretty Good AI’s demo clinic and stress-tests the voice agent.

### How it works

The system works in three stages. First, we place one call from a Twilio number to the Pretty Good AI test line. Twilio connects the call and asks our server what to do. Our server does not speak first—it sends TwiML that only listens. When the clinic’s AI agent speaks, Twilio turns that into text and posts it to our server. We log the agent’s reply, then call an LLM (Groq) with the full conversation so far and a scenario goal (e.g. “schedule an appointment,” “ask for a refill,” “ask about office hours and insurance”). The LLM returns the next thing the “patient” should say. We send that back as TwiML (“say this,” then “listen again”) and repeat. The loop continues until the LLM says to end the call or we hit a turn limit. Second, we save the full back-and-forth (patient and agent) into one transcript file per call. Third, we run a separate analyze script where you pick one transcript; it uses the same LLM to find bugs, wrong answers, or awkward phrasing and writes a bug report for that call.

I use Twilio so I don’t have to build telephony or speech recognition—I only orchestrate. I use scenario *types* (not scripted lines) so each call has a clear goal but the patient’s words are generated from the conversation; that keeps calls natural and lets us cover many situations (scheduling, reschedule, refill, office hours) with one code path. The patient listens first and only speaks in reply so we’re testing how the agent handles the real flow. Bug analysis runs offline and on a single transcript you choose, so the server stays simple and you can re-run or change the analysis without placing new calls.


