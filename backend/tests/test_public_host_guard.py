from app import main
from app.config import Settings, get_settings
from app.speech import get_synthesizer
from fakes import FakeSynthesizer
from fastapi.testclient import TestClient

TUNNEL_HOST = "random-words.trycloudflare.com"


def _settings() -> Settings:
    return Settings(
        sarvam_api_key="sarvam-key",
        whatsapp_access_token="wa-token",
        whatsapp_phone_number_id="123456",
        whatsapp_verify_token="verify-secret",
        whatsapp_app_secret="app-secret",
    )


def test_tunnel_host_blocks_everything_except_the_webhook(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = _settings
    synthesizer = FakeSynthesizer(b"mp3")
    main.app.dependency_overrides[get_synthesizer] = lambda: synthesizer
    headers = {"Host": TUNNEL_HOST}

    for path in ("/", "/index.html", "/assets/app.js", "/api/health", "/api/config"):
        resp = client.get(path, headers=headers)
        assert resp.status_code == 404, path
        assert resp.json() == {"error": "not_found"}

    check = client.post("/api/check", data={"text": "OTP share pannunga"}, headers=headers)
    assert check.status_code == 404
    assert check.json() == {"error": "not_found"}

    speak = client.post("/api/speak", json={"text": "vanakkam"}, headers=headers)
    assert speak.status_code == 404
    assert speak.json() == {"error": "not_found"}
    assert synthesizer.calls == []


def test_tunnel_host_with_port_and_mixed_case_is_still_blocked(client: TestClient) -> None:
    resp = client.get("/api/health", headers={"Host": "Random.TryCloudflare.com:443"})
    assert resp.status_code == 404


def test_tunnel_host_still_reaches_webhook_handshake(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = _settings
    params = {
        "hub.mode": "subscribe",
        "hub.verify_token": "verify-secret",
        "hub.challenge": "challenge-1",
    }
    resp = client.get("/api/whatsapp/webhook", params=params, headers={"Host": TUNNEL_HOST})
    assert resp.status_code == 200
    assert resp.text == "challenge-1"


def test_localhost_is_unaffected(client: TestClient) -> None:
    for host in ("localhost:8000", "127.0.0.1:8000", "testserver"):
        resp = client.get("/api/health", headers={"Host": host})
        assert resp.status_code == 200, host
        assert resp.json() == {"status": "ok"}


def test_custom_public_host_suffix_is_honoured(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        public_host_suffixes=("tunnel.example",)
    )
    assert client.get("/api/health", headers={"Host": "a.tunnel.example"}).status_code == 404
    assert client.get("/api/health", headers={"Host": TUNNEL_HOST}).status_code == 200


def test_lookalike_domain_is_not_treated_as_public(client: TestClient) -> None:
    resp = client.get("/api/health", headers={"Host": "notrycloudflare.com"})
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_bare_suffix_domain_is_blocked(client: TestClient) -> None:
    resp = client.get("/api/health", headers={"Host": "trycloudflare.com"})
    assert resp.status_code == 404
    assert resp.json() == {"error": "not_found"}


def test_tunnel_host_blocks_paths_that_only_start_with_the_webhook_path(
    client: TestClient,
) -> None:
    resp = client.get("/api/whatsapp/webhook/extra", headers={"Host": TUNNEL_HOST})
    assert resp.status_code == 404
    assert resp.json() == {"error": "not_found"}


def test_suffix_with_leading_dot_still_blocks_subdomains(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        public_host_suffixes=(".tunnel.example",)
    )
    resp = client.get("/api/health", headers={"Host": "a.tunnel.example"})
    assert resp.status_code == 404
    assert resp.json() == {"error": "not_found"}


def test_hosted_domain_suffix_blocks_app_but_reaches_webhook_handler(
    client: TestClient,
) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        whatsapp_access_token="wa-token",
        whatsapp_phone_number_id="123456",
        whatsapp_verify_token="verify-secret",
        whatsapp_app_secret="app-secret",
        public_host_suffixes=("onrender.com",),
    )
    headers = {"Host": "cyber-thambi.onrender.com"}

    health = client.get("/api/health", headers=headers)
    assert health.status_code == 404
    assert health.json() == {"error": "not_found"}

    # No handshake parameters: the handler itself rejects the missing verify token.
    webhook = client.get("/api/whatsapp/webhook", headers=headers)
    assert webhook.status_code == 403
    assert "not_found" not in webhook.text


def test_hosted_domain_with_trailing_dot_is_still_public(client: TestClient) -> None:
    main.app.dependency_overrides[get_settings] = lambda: Settings(
        whatsapp_access_token="wa-token",
        whatsapp_phone_number_id="123456",
        whatsapp_verify_token="verify-secret",
        whatsapp_app_secret="app-secret",
        public_host_suffixes=("onrender.com",),
    )
    resp = client.get("/api/health", headers={"Host": "cyber-thambi.onrender.com."})
    assert resp.status_code == 404
    assert resp.json() == {"error": "not_found"}
