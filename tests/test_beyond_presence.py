import pytest
from app.services import beyond_presence_service
from app.services.beyond_presence_service import (
    BeyondPresenceUnavailableError,
    create_video_session,
)


def test_managed_agent_embed_url_uses_documented_host(monkeypatch):
    monkeypatch.setattr(beyond_presence_service, "BEYOND_PRESENCE_AGENT_ID", "agent-123")
    result = create_video_session("session-123")
    assert result["embed_url"] == "https://bey.chat/agent-123"
    assert result["provider"] == "beyond_presence_managed_agent"


def test_missing_agent_uses_text_fallback(monkeypatch):
    monkeypatch.setattr(beyond_presence_service, "BEYOND_PRESENCE_AGENT_ID", "")
    with pytest.raises(BeyondPresenceUnavailableError, match="Text Interview"):
        create_video_session("session-123")


def test_invalid_agent_id_is_rejected(monkeypatch):
    monkeypatch.setattr(beyond_presence_service, "BEYOND_PRESENCE_AGENT_ID", 'agent"><script>')
    with pytest.raises(BeyondPresenceUnavailableError, match="invalid"):
        create_video_session("session-123")
