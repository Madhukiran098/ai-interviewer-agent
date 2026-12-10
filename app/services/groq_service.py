import json
from pathlib import Path
from typing import Any
import httpx
from groq import Groq
from groq.types.chat import ChatCompletion
from app.config import GROQ_API_KEY, GROQ_MODEL, API_TIMEOUT_SECONDS

PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"


class GroqUnavailableError(RuntimeError):
    pass


def _friendly_error_message(exc: Exception) -> str:
    status_code = getattr(exc, "status_code", None)
    error_type = type(exc).__name__.lower()

    if status_code == 401 or "authentication" in error_type:
        return "Groq rejected the API key. Check GROQ_API_KEY in Streamlit secrets or your local .env file."
    if status_code == 403:
        return "Groq denied access. Check that this account and API key can use the configured model."
    if status_code == 429 or "ratelimit" in error_type:
        return "Groq is rate-limited or the account quota is exhausted. Wait, check Groq usage, and retry."
    if status_code == 404:
        return f"Groq could not find model '{GROQ_MODEL}'. Check the current Groq model catalogue."
    if status_code == 400 or "badrequest" in error_type:
        return (
            f"Groq rejected the request for model '{GROQ_MODEL}'. Check that the model is available "
            "to your account and supports JSON responses."
        )
    if "timeout" in error_type or isinstance(exc, httpx.TimeoutException):
        return "Groq did not respond before the timeout. Check your connection and retry."
    if "connection" in error_type:
        return "Could not connect to Groq. Check your internet connection and retry."
    return "Groq returned an unexpected error. Check the Streamlit terminal for the error type."


def _read_prompt(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def groq_json(prompt: str, system_prompt: str, max_retries: int = 1) -> dict[str, Any]:
    if not GROQ_API_KEY:
        raise GroqUnavailableError(
            "Groq is not configured. Add GROQ_API_KEY to Streamlit Cloud secrets or your local .env file."
        )
    client = Groq(api_key=GROQ_API_KEY, timeout=API_TIMEOUT_SECONDS, max_retries=0)
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            response: ChatCompletion = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except httpx.TimeoutException as exc:
            last_error = exc
        except json.JSONDecodeError as exc:
            last_error = exc
        except Exception as exc:
            raise GroqUnavailableError(_friendly_error_message(exc)) from exc
    raise GroqUnavailableError("The AI returned invalid JSON or timed out. Please retry.") from last_error

