import pytest
from pydantic import ValidationError

from schemas import UserCreate

from sqlalchemy import select

from database import get_db
from main import app
from models import User
from security import verify_password


def test_valid_registration():
    # Accept a valid username and password.
    user = UserCreate(
        username="sean_01",
        password="Testing123!"
    )

    assert user.username == "sean_01"


@pytest.mark.parametrize(
    "username",
    ["ab", "contains spaces", "invalid!", "a" * 31]
)
def test_reject_invalid_username(username):
    # Reject usernames outside our length and character rules.
    with pytest.raises(ValidationError):
        UserCreate(
            username=username,
            password="Testing123!"
        )


@pytest.mark.parametrize("password", ["short", "a" * 129])
def test_reject_invalid_password_length(password):
    # Passwords must contain between 8 and 128 characters.
    with pytest.raises(ValidationError):
        UserCreate(
            username="sean",
            password=password
        )


def test_reject_registration_role():
    # Users must not be able to register themselves as staff.
    with pytest.raises(ValidationError):
        UserCreate(
            username="sean",
            password="Testing123!",
            role="staff"
        )

def test_register_account(client):
    # Submit valid registration information.
    response = client.post(
        "/api/register",
        json={
            "username": "sean",
            "password": "Testing123!"
        }
    )

    assert response.status_code == 201

    user = response.json()

    assert user["id"] > 0
    assert user["username"] == "sean"
    assert user["role"] == "user"

    # Sensitive password information must not be returned.
    assert "password" not in user
    assert "password_hash" not in user


def test_reject_duplicate_username(client):
    # Register an account once.
    data = {
        "username": "sean",
        "password": "Testing123!"
    }

    assert client.post("/api/register", json=data).status_code == 201

    # Registering the same username again should fail.
    response = client.post("/api/register", json=data)

    assert response.status_code == 409
    assert response.json()["detail"] == "Username unavailable"

def test_registration_stores_password_hash(client):
    password = "Testing123!"

    # Register an account through the API.
    response = client.post(
        "/api/register",
        json={
            "username": "hash_test",
            "password": password
        }
    )

    assert response.status_code == 201

    # Get the temporary database session provider.
    # This avoids accessing our real application database.
    test_db_provider = app.dependency_overrides[get_db]
    session_generator = test_db_provider()
    db = next(session_generator)

    try:
        # Retrieve the account created by the endpoint.
        user = db.scalar(
            select(User).where(User.username == "hash_test")
        )

        assert user is not None

        # The original password must not be stored.
        assert user.password_hash != password

        # The stored hash must verify the correct password.
        assert verify_password(password, user.password_hash) is True

        # It must reject an incorrect password.
        assert verify_password(
            "WrongPassword!",
            user.password_hash
        ) is False
    finally:
        # Close the generator and its database session.
        session_generator.close()