"""Avatar session service exposed under a concise module name."""

from app.services.beyond_presence_service import (
    BeyondPresenceUnavailableError,
    create_video_session,
)

__all__ = ["BeyondPresenceUnavailableError", "create_video_session"]
