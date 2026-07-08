import pytest
from fastapi.testclient import TestClient
import httpx

from src.main import app
from src.api.event_routes import get_third_party_service


class _FakeServiceOK:
    async def generate_event_description(self, event):
        return {"content": f"Copy for {event.event_name}"}


class _FakeServiceError:
    async def generate_event_description(self, event):
        raise httpx.HTTPError("boom")


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def test_generate_event_description_returns_service_content():
    app.dependency_overrides[get_third_party_service] = lambda: _FakeServiceOK()
    client = TestClient(app)

    response = client.post("/generate_event_description", json={"event_name": "PyCon"})

    assert response.status_code == 200
    assert response.json() == {"content": "Copy for PyCon"}


def test_generate_event_description_maps_httpx_error_to_502():
    app.dependency_overrides[get_third_party_service] = lambda: _FakeServiceError()
    client = TestClient(app)

    response = client.post("/generate_event_description", json={"event_name": "PyCon"})

    assert response.status_code == 502
    assert response.json()["detail"] == "boom"


def test_generate_event_description_requires_event_name():
    client = TestClient(app)

    response = client.post("/generate_event_description", json={})

    assert response.status_code == 422


def test_root_endpoint():
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to Cortado Smarty!"}
