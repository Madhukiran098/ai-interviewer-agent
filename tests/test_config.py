from types import SimpleNamespace

import app.config as config
from streamlit.errors import StreamlitSecretNotFoundError


def test_get_setting_prefers_environment(monkeypatch):
    monkeypatch.setenv("AI_INTERVIEWER_TEST_SETTING", "from-env")
    monkeypatch.setattr(config, "st", SimpleNamespace(secrets={"AI_INTERVIEWER_TEST_SETTING": "from-secret"}))

    assert config._get_setting("AI_INTERVIEWER_TEST_SETTING", "default") == "from-env"


def test_get_setting_reads_streamlit_secret(monkeypatch):
    monkeypatch.delenv("AI_INTERVIEWER_TEST_SETTING", raising=False)
    monkeypatch.setattr(config, "st", SimpleNamespace(secrets={"AI_INTERVIEWER_TEST_SETTING": "from-secret"}))

    assert config._get_setting("AI_INTERVIEWER_TEST_SETTING", "default") == "from-secret"


def test_get_setting_uses_default_without_secrets_or_environment(monkeypatch):
    monkeypatch.delenv("AI_INTERVIEWER_TEST_SETTING", raising=False)

    class MissingSecrets:
        @property
        def secrets(self):
            raise StreamlitSecretNotFoundError("Secrets are unavailable")

    monkeypatch.setattr(config, "st", MissingSecrets())

    assert config._get_setting("AI_INTERVIEWER_TEST_SETTING", "default") == "default"


def test_cors_origins_supports_toml_string_array(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    monkeypatch.setattr(config, "st", SimpleNamespace(secrets={"CORS_ORIGINS": ["https://example.com", " "]}))

    assert config._get_cors_origins() == ["https://example.com"]
