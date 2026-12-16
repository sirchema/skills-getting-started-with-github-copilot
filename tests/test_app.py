import src.app as app_module
from fastapi.testclient import TestClient
import pytest


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        app_module,
        "activities",
        {
            "Chess Club": {
                "description": "Play chess",
                "schedule": "Fridays",
                "max_participants": 3,
                "participants": ["existing@example.com"],
            }
        },
    )
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_get_activities_returns_current_data_without_caching(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["Chess Club"]["participants"] == ["existing@example.com"]


def test_signup_adds_participant_and_activity_list_is_up_to_date(client):
    signup_response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "new@example.com"},
    )

    assert signup_response.status_code == 200
    assert signup_response.json()["message"] == "Signed up new@example.com for Chess Club"

    activities_response = client.get("/activities")
    assert activities_response.json()["Chess Club"]["participants"] == [
        "existing@example.com",
        "new@example.com",
    ]


def test_signup_rejects_duplicate_participant(client):
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 400
    assert client.get("/activities").json()["Chess Club"]["participants"] == [
        "existing@example.com"
    ]


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/Unknown/signup",
        params={"email": "new@example.com"},
    )

    assert response.status_code == 404


def test_unregister_removes_participant(client):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Unregistered existing@example.com from Chess Club"
    assert client.get("/activities").json()["Chess Club"]["participants"] == []


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 404


def test_unregister_rejects_unregistered_participant(client):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "missing@example.com"},
    )

    assert response.status_code == 404
