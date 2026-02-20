# Pretty Good AI — Engineering Challenge

A **voice bot** that:

- Calls the Pretty Good AI test phone line
- Acts like a patient and talks through different situations (scheduling, refills, questions, etc.)
- Saves and transcribes each call
- Can look at transcripts and find bugs or bad answers from the AI agent

---

## Simple setup steps

### Step 1: What you need

- **Python** 3.10 or newer
- A **Twilio** account with Voice turned on and a real phone number you bought
- **ngrok** — so Twilio can reach your computer. Install: `brew install ngrok` (Mac) or get it from [ngrok.com](https://ngrok.com/download). Sign up free at [ngrok.com](https://dashboard.ngrok.com/signup).
- (Optional) **Groq API key** — for automatic bug reports

**Get a Twilio number (if you don’t have one):**

1. Sign up at [twilio.com](https://www.twilio.com/try-twilio)
2. In Twilio, go to **Phone Numbers** → **Manage** → **Buy a number**
3. Pick a number that supports **Voice** (most US numbers do)
4. Buy it. Copy the number (e.g. `+18055551234`) — this is your `TWILIO_FROM_NUMBER`

You must use a real Twilio number. Placeholders like `+19999999999` will not work.

---

### Step 2: Get the code and install

1. Clone the repo and go into the folder:
   ```bash
   git clone <your_repo_url>
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Mac/Linux
   # .venv\Scripts\activate    # Windows
   ```

3. Install packages:
   ```bash
   pip install -r requirements.txt
   ```

---

### Step 3: Set up ngrok

1. Install ngrok (if you didn’t already):
   ```bash
   brew install ngrok
   ```
   Or download from [ngrok.com/download](https://ngrok.com/download).

2. Sign up at [ngrok.com](https://dashboard.ngrok.com/signup) and get your **authtoken**.

3. Tell ngrok your token:
   ```bash
   ngrok config add-authtoken YOUR_AUTHTOKEN
   ```

---

### Step 4: Create your `.env` file

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```

2. Open `.env` and fill in:(If you need any keys, I can provide you for testing)

   - **TWILIO_ACCOUNT_SID** — from [Twilio Console](https://console.twilio.com)
   - **TWILIO_AUTH_TOKEN** — from Twilio Console
   - **TWILIO_FROM_NUMBER** — your Twilio number (e.g. `+18055551234`). Must be a number you bought.
   - **PGAI_TEST_NUMBER** — use `+18054398008`
   - **PUBLIC_BASE_URL** — you will set this in Step 6 (your ngrok URL)
   - **GROQ_API_KEY** — (optional) for bug analysis
   
---

### Step 5: Run the server and ngrok

1. **Terminal 1** — start the server:
   ```bash
   python -m src.server
   ```
   It runs on port 8000 by default.

2. **Terminal 2** — start ngrok:
   ```bash
   ngrok http 8000
   ```

3. In the ngrok window, copy the **HTTPS** URL (e.g. `https://abcd-1234.ngrok-free.app`).

4. Put that URL in your `.env` file:
   ```
   PUBLIC_BASE_URL=https://abcd-1234.ngrok-free.app
   ```
   (Use your real ngrok URL, no trailing slash.)

Keep both terminals open. If you restart ngrok, the URL changes — update `.env` again.

---

### Step 6: Run the test calls

From the project root (the folder that has `README.md`), with the server and ngrok still running:

```bash
python -m src.make_calls
```

This will call the Pretty Good AI line and run the patient scenarios. Transcripts are saved in `data/transcripts/`.

---

### Step 7: (Optional) Get a bug report

After you have at least 10 calls, you can generate a bug report:

```bash
python -m src.analyze_transcripts
```

This reads the transcripts and writes a report to `bug_report.md`. You need a Groq API key in `.env` for this to work.

---

## Quick reference: run again later

When everything is already set up:

1. **Terminal 1:** `python -m src.server`
2. **Terminal 2:** `ngrok http 8000` (if the URL changed, update `PUBLIC_BASE_URL` in `.env`)
3. **Terminal 3:** `python -m src.make_calls`

---

## Main files

- **src/server.py** — Web server for Twilio; plays patient lines and saves transcripts
- **src/make_calls.py** — Starts the automated calls
- **src/scenarios.py** — Patient scenarios and scripts
- **src/analyze_transcripts.py** — Builds the bug report from transcripts
- **architecture.md** — How the system is designed

---

## Important notes

- Twilio and optional Groq usage can cost money; check your usage.
- Free ngrok URLs change when you restart ngrok. Paid ngrok can give you a fixed URL.
# PreetyGoodAI
# PGAI
