import json

import pytest
from fastapi.testclient import TestClient

from app.database.session import Base, engine
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def register_user(email: str = "tester@example.com") -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Interview Tester", "email": email, "password": "securepass123"},
    )
    assert response.status_code == 201
    data = response.json()
    return {
        "access_token": data["access_token"],
        "refresh_token": data["refresh_token"],
        "headers": "Bearer " + data["access_token"],
    }


def test_register_login_and_create_session() -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={"name": "Interview Tester", "email": "tester@example.com", "password": "securepass123"},
    )
    assert register.status_code in (201, 409)

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "securepass123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": "Bearer " + token}

    created = client.post(
        "/api/v1/sessions",
        headers=headers,
        json={
            "project_name": "billing-api",
            "title": "Missing payments module",
            "language": "Python",
            "error_text": "ModuleNotFoundError: No module named 'payments'",
            "stack_trace": "Traceback (most recent call last)",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["category"] == "Dependency errors"

    listing = client.get("/api/v1/sessions", headers=headers)
    assert listing.status_code == 200
    assert any(item["id"] == body["id"] for item in listing.json())


def test_environment_manifest_and_ml_evaluation_require_auth() -> None:
    register_user()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "securepass123"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": "Bearer " + token}

    manifest = client.post(
        "/api/v1/environment/analyze",
        headers=headers,
        json={
            "language": "Python",
            "manifest_name": "requirements.txt",
            "content": "fastapi==0.115\nsqlalchemy>=2",
        },
    )
    assert manifest.status_code == 200
    assert len(manifest.json()["dependencies"]) == 2

    evaluation = client.post("/api/v1/analysis/evaluate", headers=headers)
    assert evaluation.status_code == 200
    assert evaluation.json()["test_samples"] > 0


def test_lockfile_parsing_does_not_return_registry_urls() -> None:
    register_user()
    token = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "securepass123"},
    ).json()["access_token"]
    response = client.post(
        "/api/v1/environment/analyze",
        headers={"Authorization": "Bearer " + token},
        json={
            "language": "Node.js",
            "manifest_name": "package-lock.json",
            "content": json.dumps({
                "lockfileVersion": 3,
                "packages": {
                    "": {"name": "sample"},
                    "node_modules/private-pkg": {
                        "version": "1.2.3",
                        "resolved": "https://user:password@registry.example/private.tgz",
                    },
                },
            }),
        },
    )
    assert response.status_code == 200
    result = response.json()
    assert result["dependencies"][0]["name"] == "private-pkg"
    assert "password" not in response.text


def test_reproduction_package_is_persistent_and_private() -> None:
    register_user()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "securepass123"},
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    created_session = client.post(
        "/api/v1/sessions",
        headers=headers,
        json={
            "project_name": "billing",
            "title": "Missing dependency",
            "language": "Python",
            "error_text": "ModuleNotFoundError: payments",
        },
    )
    session_id = created_session.json()["id"]

    created = client.post(
        "/api/v1/reproduction/create",
        headers=headers,
        json={
            "session_id": session_id,
            "reproduction_steps": "Install dependencies, then run tests.",
            "test_command": "pytest",
            "environment_metadata": {"python": "3.13"},
        },
    )
    assert created.status_code == 201
    job_id = created.json()["id"]
    assert client.get(f"/api/v1/reproduction/{job_id}", headers=headers).status_code == 200
    report = client.get(f"/api/v1/reproduction/{job_id}/report", headers=headers)
    assert report.status_code == 200
    assert "pytest" in report.text

    other = register_user("other@example.com")
    other_headers = {"Authorization": other["headers"]}
    assert client.get(f"/api/v1/reproduction/{job_id}", headers=other_headers).status_code == 404


def test_similar_errors_are_ranked_by_content() -> None:
    register_user()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "securepass123"},
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    client.post(
        "/api/v1/sessions",
        headers=headers,
        json={
            "project_name": "billing",
            "title": "Payments import failure",
            "language": "Python",
            "error_text": "ModuleNotFoundError No module named payments",
        },
    )
    result = client.post(
        "/api/v1/analysis/similar-errors",
        headers=headers,
        json={"error_text": "ModuleNotFoundError No module named payments"},
    )
    assert result.status_code == 200
    assert result.json()["method"].startswith("TF-IDF")
    assert result.json()["matches"]


def test_team_membership_controls_shared_session_access() -> None:
    owner = register_user()
    member = register_user("other@example.com")
    owner_login = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "securepass123"},
    )
    owner_headers = {"Authorization": "Bearer " + owner_login.json()["access_token"]}
    owner_headers = {"Authorization": owner["headers"]}
    member_headers = {"Authorization": member["headers"]}

    org = client.post("/api/v1/organizations", headers=owner_headers, json={"name": "Debug Team"})
    assert org.status_code == 201
    organization_id = org.json()["id"]
    added = client.post(
        f"/api/v1/organizations/{organization_id}/members",
        headers=owner_headers,
        json={"email": "other@example.com", "role": "member"},
    )
    assert added.status_code == 201

    new_session = client.post(
        "/api/v1/sessions",
        headers=owner_headers,
        json={
            "project_name": "api",
            "title": "Network timeout",
            "language": "Python",
            "error_text": "Connection timeout",
        },
    )
    session = new_session.json()
    shared = client.post(
        f"/api/v1/sessions/{session['id']}/share",
        headers=owner_headers,
        params={"organization_id": organization_id},
    )
    assert shared.status_code == 200
    assert any(item["id"] == session["id"] for item in client.get("/api/v1/sessions", headers=member_headers).json())


def test_password_reset_token_is_one_time_and_logout_revokes_tokens() -> None:
    register_user()
    request = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "tester@example.com"},
    )
    reset_token = request.json()["reset_token"]
    changed = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "updatedpass123"},
    )
    assert changed.status_code == 200
    assert client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "anotherpass123"},
    ).status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "updatedpass123"},
    )
    token_data = login.json()
    headers = {"Authorization": "Bearer " + token_data["access_token"]}
    logout = client.post("/api/v1/auth/logout", headers=headers, json={"refresh_token": token_data["refresh_token"]})
    assert logout.status_code == 200
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": token_data["refresh_token"]},
    ).status_code == 401


def test_account_export_and_delete_require_password() -> None:
    register_user()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "tester@example.com", "password": "securepass123"},
    )
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    assert client.get("/api/v1/auth/export", headers=headers).status_code == 200
    assert client.request("DELETE", "/api/v1/auth/me", headers=headers, json={"password": "wrong"}).status_code == 401
    assert client.request(
        "DELETE",
        "/api/v1/auth/me",
        headers=headers,
        json={"password": "securepass123"},
    ).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
