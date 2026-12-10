import os
from pathlib import Path
from dotenv import load_dotenv
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

load_dotenv()


def _get_setting(name, default):
    if name in os.environ:
        return os.environ[name]
    try:
        return st.secrets.get(name, default)
    except StreamlitSecretNotFoundError:
        return default


def _get_cors_origins():
    origins = _get_setting("CORS_ORIGINS", "http://localhost:8501")
    if isinstance(origins, str):
        origins = origins.split(",")
    elif not isinstance(origins, list) or not all(isinstance(item, str) for item in origins):
        raise ValueError("CORS_ORIGINS must be a comma-separated string or a list of strings.")
    return [item.strip() for item in origins if item.strip()]


BASE_DIR = Path(__file__).resolve().parent.parent
GROQ_API_KEY = _get_setting("GROQ_API_KEY", "")
GROQ_MODEL = _get_setting("GROQ_MODEL", "llama-3.3-70b-versatile")
BEYOND_PRESENCE_API_KEY = _get_setting("BEYOND_PRESENCE_API_KEY", "")
BEYOND_PRESENCE_AGENT_ID = _get_setting("BEYOND_PRESENCE_AGENT_ID", "")
MAX_UPLOAD_SIZE_MB = int(_get_setting("MAX_UPLOAD_SIZE_MB", "5"))
MAX_RESUME_TEXT_CHARS = int(_get_setting("MAX_RESUME_TEXT_CHARS", "12000"))
INTERVIEW_QUESTION_COUNT = int(_get_setting("INTERVIEW_QUESTION_COUNT", "7"))
API_TIMEOUT_SECONDS = float(_get_setting("API_TIMEOUT_SECONDS", "30"))
DATABASE_URL = _get_setting("DATABASE_URL", f"sqlite:///{BASE_DIR / 'interview.db'}")
CORS_ORIGINS = _get_cors_origins()
APP_RETENTION_DAYS = int(_get_setting("APP_RETENTION_DAYS", "30"))

