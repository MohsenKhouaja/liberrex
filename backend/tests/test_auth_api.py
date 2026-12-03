import os
from datetime import UTC, datetime, timedelta

import jwt

from fastapi.testclient import TestClient

from app.main import app


def test_seeded_employee_can_log_in_without_exposing_password_hash():
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/login",
            json={
                "email": "employee1@liberrex.test",
                "password": os.environ["DEMO_PASSWORD"],
            },
        )

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["token_type"] == "bearer"
    assert payload["access_token"]
    assert payload["user"]["role"] == "EMPLOYEE"
    assert "password_hash" not in payload["user"]


def test_task_list_requires_authentication_with_consistent_error():
    with TestClient(app) as client:
        response = client.get("/api/tasks")

    assert response.status_code == 401
    assert response.json() == {
        "error": {"code": "unauthorized", "message": "Authentication required"}
    }


def test_expired_token_cannot_list_tasks():
    with TestClient(app) as client:
        login = client.post(
            "/api/auth/login",
            json={"email": "employee1@liberrex.test", "password": os.environ["DEMO_PASSWORD"]},
        )
        user_id = login.json()["data"]["user"]["id"]
        expired = jwt.encode(
            {"sub": user_id, "exp": datetime.now(UTC) - timedelta(minutes=1)},
            os.environ["JWT_SECRET"],
            algorithm="HS256",
        )
        response = client.get("/api/tasks", headers={"Authorization": f"Bearer {expired}"})

    assert response.status_code == 401


def test_unknown_api_route_uses_error_envelope():
    response = TestClient(app).get("/api/unknown")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Not Found"}
    }
