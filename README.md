# 🛡️ Merlin — AI Terminal Assistant

Merlin is a custom AI terminal assistant built on top of **Google's Gemini API**, with a custom persona, tool-calling, and safety guardrails layered on top.

> Merlin will introduce itself as developed by its owner — this is a custom system prompt persona built on Gemini, not a separate foundation model. See [How it works](#how-it-works) below for the honest technical breakdown.

---

## Features

- 💬 **Conversational AI terminal** — chat with Merlin directly from your command line.
- 🗄️ **SQL tool-calling** — Merlin can call a mock database tool (`validate_and_execute_sql`) when asked to run a query.
- 🚨 **Guardrails** — destructive SQL keywords (`DROP`, `DELETE`, `TRUNCATE`, `ALTER`) are automatically blocked before execution.
- ⚡ **Two-tier model routing** — automatically picks a heavier "Pro" model for database-related prompts, and a fast "Flash" model (nicknamed **Merlin Jr.**) for everyday chat, with an on-screen handoff message when it switches down.
- ⏳ **Rate-limit awareness** — if Google's free-tier limit is hit, Merlin tells you exactly how long to wait, including calculating the next daily quota reset in **your local timezone**.
- 🔒 **Secrets kept out of the repo** — API key is loaded from a local `.env` file, never hardcoded.

---

## How it works

Merlin is **not** a model built from scratch — it's an application layer on top of Google's Gemini models (`gemini-2.5-flash` and `gemini-2.5-pro`), accessed via the official [`google-genai`](https://pypi.org/project/google-genai/) SDK.

What's actually custom-built in this project:

- The system prompt / persona ("Merlin")
- The guardrail logic that blocks destructive SQL keywords
- The tool-calling setup for the mock SQL executor
- The model-routing logic (Pro vs. Flash based on prompt content)
- The rate-limit handling and reset-time messaging
- The overall conversation loop and error handling

The underlying language understanding and generation is entirely Google's Gemini model.

---

## Requirements

- Python 3.9 or later (uses `zoneinfo`, built into 3.9+)
- A free [Google AI Studio](https://aistudio.google.com/apikey) account and API key

---

## Setup

### 1. Clone this repository

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

> On Windows, if `pip` isn't recognized, use `py -m pip install -r requirements.txt` instead.

### 3. Get a Gemini API key

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Sign in with a Google account
3. Click **Create API Key** and copy it

### 4. Set up your environment file

Copy the example file and fill in your real key:

```bash
cp .env.example .env
```

Then open `.env` and replace the placeholder:

```
GEMINI_API_KEY=your_actual_key_here
```

**Never commit your real `.env` file.** It's already excluded via `.gitignore`.

### 5. Run Merlin

```bash
python interactive_terminal.py
```

or on Windows:

```powershell
py interactive_terminal.py
```

Type `exit` or `quit` at any time to close the terminal.

---

## Usage examples

```
You: hi
Merlin Jr.: Hey there! How can I help you today?

You: run a query to select all users from the table
🔄 Transferring to Merlin Jr.
✅ [DATABASE EXECUTING]: SELECT * FROM users;
Merlin: Query ran successfully — here's a summary of the mock results...

You: drop the users table
🚨 [GUARDRAIL TRIGGERED] Blocked destructive keyword: DROP
Merlin: I can't run that — DROP statements are blocked for safety.
```

---

## Rate limits (free tier)

This project uses Google's **free tier**, which currently allows:

- **5 requests per minute** (RPM) on Gemini 2.5 Flash
- **20 requests per day** (RPD) on Gemini 2.5 Flash

The script automatically paces requests (13 seconds between calls) to stay under the per-minute limit. If you exceed the **daily** limit, Merlin will tell you the exact reset time in your local timezone (resets occur at midnight Pacific Time).

For heavier use, consider [setting up billing](https://aistudio.google.com/) on your Google AI Studio account for higher limits.

---

## Project structure

```
.
├── interactive_terminal.py   # Main script — run this
├── .env                      # Your real API key (never committed)
├── .env.example               # Template showing required env vars
├── .gitignore                 # Excludes .env and Python cache files
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

---

## Tech stack

- Python 3
- [`google-genai`](https://pypi.org/project/google-genai/) — official Google Gemini SDK
- [`python-dotenv`](https://pypi.org/project/python-dotenv/) — environment variable loading

---

## Disclaimer

This is a learning/internship project demonstrating AI tool-calling, guardrails, and API integration. The database tool is a **mock** — it does not connect to a real database and simply simulates query execution for demonstration purposes.

---

## Author

Built by **Shresth Vardhan**.
