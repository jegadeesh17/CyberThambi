from collections.abc import Iterator

import pytest
from app.config import Settings, get_settings
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def default_test_settings() -> Iterator[None]:
    """Ensure tests never read the host `.env` file by default."""
    app.dependency_overrides[get_settings] = lambda: Settings(sarvam_api_key="")
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide a FastAPI TestClient running app lifespan."""
    with TestClient(app) as test_client:
        yield test_client
