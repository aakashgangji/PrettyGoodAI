## Architecture Overview

This project implements an **automated patient voice bot** that calls Pretty Good AI’s demo clinic and stress-tests the voice agent.

### How it works

The system works in three stages. First, we place a call from a Twilio number to the Pretty Good AI test line. Twilio connects the call and then asks our server what to do. Our server sends back instructions (TwiML): “say this as the patient” and “listen for the other side’s reply.” When the AI agent speaks, Twilio turns that into text and sends it back to us. We log it, decide what the “patient” should say next (using a scenario and an LLM), and send more instructions. This loop continues until the call ends. Second, we save the full back-and-forth (patient and agent) into a transcript file per call. Third, we run a separate script that reads those transcripts and uses an LLM (Groq) to find bugs, wrong answers, or poor behavior and writes a single bug report.

I chose Twilio so I didn’t have to build telephony or speech recognition myself, I only orchestrate. I use scripted scenarios (e.g. “schedule an appointment,” “ask for a refill”) so every run is reproducible and I can target specific workflows. We do bug analysis offline, after calls finish, so the live server stays simple and we can re-run or tweak the analysis without placing new calls.


