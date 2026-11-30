import pytest
from app import config


def test_whatsapp_enabled_requires_all_four_fields_non_blank() -> None:
    base = {
        "whatsapp_access_token": "tok",
        "whatsapp_phone_number_id": "123",
        "whatsapp_verify_token": "ver",
        "whatsapp_app_secret": "sec",
    }
    assert config.Settings(**base).whatsapp_enabled is True
    assert config.Settings().whatsapp_enabled is False

    for field in base:
        missing = dict(base)
        missing[field] = "   "
        assert config.Settings(**missing).whatsapp_enabled is False


def test_whatsapp_constants_and_default_graph_version() -> None:
    settings = config.Settings()
    assert settings.whatsapp_graph_version == "v23.0"
    assert settings.whatsapp_timeout_s == 10.0
    assert settings.whatsapp_max_audio_bytes == 5_000_000
    assert settings.whatsapp_reply_max_chars == 4000


def test_load_settings_reads_whatsapp_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.setenv("WHATSAPP_ACCESS_TOKEN", "  wa-tok  ")
    monkeypatch.setenv("WHATSAPP_PHONE_NUMBER_ID", "998877")
    monkeypatch.setenv("WHATSAPP_VERIFY_TOKEN", "verify-me")
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "app-sec")
    monkeypatch.setenv("WHATSAPP_GRAPH_VERSION", "v24.0")

    loaded = config.load_settings()
    assert loaded.whatsapp_access_token == "wa-tok"
    assert loaded.whatsapp_phone_number_id == "998877"
    assert loaded.whatsapp_verify_token == "verify-me"
    assert loaded.whatsapp_app_secret == "app-sec"
    assert loaded.whatsapp_graph_version == "v24.0"
    assert loaded.whatsapp_enabled is True


def test_public_host_suffixes_default_and_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.delenv("PUBLIC_HOST_SUFFIXES", raising=False)
    assert config.load_settings().public_host_suffixes == ("trycloudflare.com",)

    monkeypatch.setenv("PUBLIC_HOST_SUFFIXES", " Example.org , ,ngrok.app ")
    assert config.load_settings().public_host_suffixes == ("example.org", "ngrok.app")

    monkeypatch.setenv("PUBLIC_HOST_SUFFIXES", "  ")
    assert config.load_settings().public_host_suffixes == ("trycloudflare.com",)


def test_spoken_reply_defaults_off_and_parses_truthy_env_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    assert config.Settings().spoken_reply is False

    monkeypatch.delenv("SPOKEN_REPLY", raising=False)
    assert config.load_settings().spoken_reply is False

    for value in ("1", "true", "TRUE", " Yes ", "on", "On"):
        monkeypatch.setenv("SPOKEN_REPLY", value)
        assert config.load_settings().spoken_reply is True, value

    for value in ("", "0", "false", "no", "off", "maybe"):
        monkeypatch.setenv("SPOKEN_REPLY", value)
        assert config.load_settings().spoken_reply is False, value
