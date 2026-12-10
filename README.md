# AI Interviewer

AI Interviewer is a Python MVP for resume-aware mock interviews. It uses a cohesive blue-and-white Streamlit interface with Rithika as the text interviewer; Groq for structured resume analysis, question planning, adaptive follow-ups, and answer evaluation; SQLite for local session storage; and FastAPI for a documented REST API.

## Features

- PDF resume validation and selectable-text extraction
- Conversational collection of candidate name and target role
- Structured resume profile with candidate corrections and confirmation
- Text interview with one question at a time and Groq-generated follow-ups
- 7-question configurable beginner-to-intermediate interview plan
- Groq answer evaluation and transparent Python-calculated weighted scores
- Optional Groq-generated resume project recommendation based on interview feedback
- Printable, downloadable practice report
- Session deletion and 30-day default retention
- Embedded Beyond Presence Managed Agent when configured, with text-mode fallback
- Streamlit email/password accounts with a no-account demo mode

## Setup

Python 3.11+ is recommended.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add `GROQ_API_KEY` to `.env`. Choose a currently available Groq model with `GROQ_MODEL`; model availability can change, so consult the [Groq supported models](https://console.groq.com/docs/models) page.

## Run the Streamlit application

```powershell
streamlit run app/main.py
```

Open `http://localhost:8501`.

Create an account from the landing page to access the interview application, or choose **Try Demo** to start without an account. Accounts are stored in the configured database and passwords are PBKDF2-hashed. Email ownership is not verified, password-reset emails are not configured, and account deletion is not yet available in the UI.

## Deploy on Streamlit Community Cloud

In the app's **Settings → Secrets**, add the provider settings as TOML:

```toml
GROQ_API_KEY = "your-groq-api-key"
GROQ_MODEL = "llama-3.3-70b-versatile"
BEYOND_PRESENCE_AGENT_ID = "your-managed-agent-id"
```

The app reads secrets from Streamlit Cloud and continues to support environment variables and local `.env` files. `DATABASE_URL` can also be supplied as a secret. Its default is a project-local SQLite file, which is not durable across Cloud restarts; use a persistent database for production records. Do not upload or replace the local `interview.db` as part of deployment.

## Run the FastAPI backend

```powershell
uvicorn app.api.main:app --reload
```

Open Swagger documentation at `http://127.0.0.1:8000/docs` and health at `http://127.0.0.1:8000/health`.

## Run tests

```powershell
pytest -q
```

## Video mode and Beyond Presence

The app embeds a Beyond Presence **Managed Agent** using the provider-documented iframe format (`https://bey.chat/{agent-id}`). To configure it:

1. Create a Managed Agent in [Beyond Presence Studio](https://bey.studio/agents).
2. Set `BEYOND_PRESENCE_AGENT_ID` in `.env` to the ID copied from your agent's link.
3. Configure the agent's prompt and voice in Studio. If it should use Groq, configure an OpenAI-compatible external LLM in Studio using Groq's supported endpoint and credentials.
4. Restart Streamlit and choose Video Interview.

The embedded Managed Agent handles its video conversation in Beyond Presence. The current app does **not** automatically receive that conversation's transcript or score it. Use Text Interview for the app's transcript, Groq evaluation, and score. We deliberately do not call an undocumented session endpoint or claim that video answers are evaluated.

Official references: [Managed Agent embed](https://docs.bey.dev/integrations/web/iframe-embedding.md), [Managed Agent setup](https://docs.bey.dev/get-started/quickstart/managed-agent.md), [Beyond Presence external LLM](https://docs.bey.dev/concepts/agents/external-llm.md), and [Speech-to-Video option](https://docs.bey.dev/get-started/quickstart/speech-to-video.md). The Speech-to-Video route requires a LiveKit voice pipeline and is not included in this Streamlit MVP.

`BEYOND_PRESENCE_API_KEY` is a private server-side setting for future supported API operations; it is not sent to the browser or required for the documented iframe embed. If the agent ID is missing, Video Interview shows a text-mode fallback.

## Privacy

The application asks for consent before an external provider receives resume or answer text. It does not store the uploaded PDF. Session and report records are retained for the configured period and can be deleted through the UI or API. Never commit `.env`, API keys, resume text, or transcripts.

The Streamlit sign-in protects the browser interface. The separate FastAPI routes remain an independent backend and should not be exposed publicly without adding API authentication and deployment-level protections.

## Scoring

The overall report score is the arithmetic mean of completed question scores. Each question score uses Relevance 25%, Knowledge and Accuracy 25%, Examples and Evidence 20%, Structure and Clarity 20%, and Problem-solving 10%. Results are approximate practice feedback, not hiring decisions or scientifically validated employment assessments.
