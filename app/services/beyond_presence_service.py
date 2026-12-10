import re
from app.config import BEYOND_PRESENCE_AGENT_ID


class BeyondPresenceUnavailableError(RuntimeError):
    pass


def create_video_session(session_id: str) -> dict:
    if not session_id:
        raise BeyondPresenceUnavailableError("An interview session is required.")
    if not BEYOND_PRESENCE_AGENT_ID:
        raise BeyondPresenceUnavailableError(
            "Beyond Presence Managed Agent is not configured. Use Text Interview instead."
        )
    if not re.fullmatch(r"[A-Za-z0-9_-]+", BEYOND_PRESENCE_AGENT_ID):
        raise BeyondPresenceUnavailableError("The configured Beyond Presence Agent ID is invalid.")
    return {
        "provider": "beyond_presence_managed_agent",
        "embed_url": f"https://bey.chat/{BEYOND_PRESENCE_AGENT_ID}",
        "session_id": session_id,
    }
