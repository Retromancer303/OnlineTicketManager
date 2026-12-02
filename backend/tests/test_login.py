import pytest
from pydantic import ValidationError

from schemas import UserLogin


def test_valid_login_input():
    # Accept a username and password.
    login = UserLogin(
        username="sean",
        password="Testing123!"
    )

    assert login.username == "sean"
    assert login.password == "Testing123!"


def test_reject_missing_password():
    # A login request must include a password.
    with pytest.raises(ValidationError):
        UserLogin(username="sean")


def test_reject_empty_password():
    # An empty password should be rejected.
    with pytest.raises(ValidationError):
        UserLogin(
            username="sean",
            password=""
        )


def test_reject_extra_login_fields():
    # Reject fields unrelated to signing in.
    with pytest.raises(ValidationError):
        UserLogin(
            username="sean",
            password="Testing123!",
            role="staff"
        )

def test_login_success(client):
    # Register an account before attempting to log in.
    client.post(
        "/api/register",
        json={
            "username": "sean",
            "password": "Testing123!"
        }
    )

    response = client.post(
        "/api/login",
        json={
            "username": "sean",
            "password": "Testing123!"
        }
    )

    assert response.status_code == 200
    assert response.json()["username"] == "sean"

    # A successful login should create a session cookie.
    assert "session" in response.cookies

    # Password information must not be returned.
    assert "password_hash" not in response.json()


def test_login_wrong_password(client):
    # Create an account with a known password.
    client.post(
        "/api/register",
        json={
            "username": "sean",
            "password": "Testing123!"
        }
    )

    response = client.post(
        "/api/login",
        json={
            "username": "sean",
            "password": "Incorrect123!"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_login_unknown_user(client):
    # Use the same error message for an unknown account.
    response = client.post(
        "/api/login",
        json={
            "username": "unknown",
            "password": "Testing123!"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"

def test_get_current_user(client):
    # Create an account and sign in.
    credentials = {
        "username": "sean",
        "password": "Testing123!"
    }

    client.post("/api/register", json=credentials)
    login = client.post("/api/login", json=credentials)

    assert login.status_code == 200

    # The test client automatically sends the login cookie.
    response = client.get("/api/me")

    assert response.status_code == 200
    assert response.json()["username"] == "sean"
    assert response.json()["role"] == "user"


def test_current_user_requires_login(client):
    # Requests without a login cookie should be rejected.
    response = client.get("/api/me")

    assert response.status_code == 401


def test_logout(client):
    # Register and log in before logging out.
    credentials = {
        "username": "sean",
        "password": "Testing123!"
    }

    client.post("/api/register", json=credentials)
    client.post("/api/login", json=credentials)

    # Clear the signed-in session.
    response = client.post("/api/logout")

    assert response.status_code == 204

    # The client should no longer be authenticated.
    response = client.get("/api/me")

    assert response.status_code == 401