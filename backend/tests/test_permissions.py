# Tests for authentication, ticket ownership and admin permissions.
import pytest
from sqlalchemy import select

from database import get_db
from main import app
from models import Ticket, User


@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/api/tickets"),
        ("GET", "/api/tickets/1"),
        ("POST", "/api/tickets"),
        ("PUT", "/api/tickets/1"),
        ("DELETE", "/api/tickets/1")
    ]
)
def test_ticket_requests_require_login(client, method, path):
    # Use the client without logging in.
    data = {
        "title": "Printer broken",
        "description": "The printer will not start.",
        "category": "Hardware",
        "priority": "High"
    }

    if method == "PUT":
        data["status"] = "Open"

    # Send valid data where a request body is required.
    response = client.request(
        method,
        path,
        json=data if method in ("POST", "PUT") else None
    )

    # Every ticket operation should require login.
    assert response.status_code == 401


def test_ticket_records_its_owner(ticket_client):
    # Find the currently signed-in account.
    user = ticket_client.get("/api/me").json()

    # Create a ticket using that account.
    response = ticket_client.post(
        "/api/tickets",
        json={
            "title": "Keyboard broken",
            "description": "Several keys do not work.",
            "category": "Hardware",
            "priority": "Medium"
        }
    )

    assert response.status_code == 201
    ticket_id = response.json()["id"]

    # Inspect the ticket in the temporary test database.
    session_generator = app.dependency_overrides[get_db]()
    db = next(session_generator)

    try:
        ticket = db.get(Ticket, ticket_id)

        assert ticket is not None
        assert ticket.owner_id == user["id"]
    finally:
        session_generator.close()


def test_user_cannot_list_another_users_tickets(client, ticket_client):
    # Create a ticket belonging to ticket_user.
    created = ticket_client.post(
        "/api/tickets",
        json={
            "title": "Private ticket",
            "description": "Only its owner or an admin should see this.",
            "category": "Other",
            "priority": "Low"
        }
    )

    assert created.status_code == 201

    # Both fixtures share the same client.
    # Log out before signing in as another user.
    client.post("/api/logout")

    credentials = {
        "username": "another_user",
        "password": "Testing123!"
    }

    assert client.post(
        "/api/register", json=credentials
    ).status_code == 201

    assert client.post(
        "/api/login", json=credentials
    ).status_code == 200

    # The other user's list should not contain the private ticket.
    response = client.get("/api/tickets")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_user_cannot_access_another_users_ticket(
    client, ticket_client, method
):
    # Create a ticket using the first account.
    data = {
        "title": "Private ticket",
        "description": "This belongs to the first user.",
        "category": "Other",
        "priority": "Low"
    }

    created = ticket_client.post("/api/tickets", json=data)
    assert created.status_code == 201

    ticket_id = created.json()["id"]

    # Switch to a second account.
    client.post("/api/logout")

    credentials = {
        "username": "another_user",
        "password": "Testing123!"
    }

    assert client.post(
        "/api/register", json=credentials
    ).status_code == 201

    assert client.post(
        "/api/login", json=credentials
    ).status_code == 200

    # Attempt to read, change or delete the first user's ticket.
    response = client.request(
        method,
        f"/api/tickets/{ticket_id}",
        json={**data, "status": "Open"} if method == "PUT" else None
    )

    # Do not reveal whether another user's ticket exists.
    assert response.status_code == 404


def test_normal_user_cannot_change_status(ticket_client):
    # Create a ticket owned by the signed-in user.
    data = {
        "title": "Printer broken",
        "description": "The printer will not start.",
        "category": "Hardware",
        "priority": "Medium"
    }

    created = ticket_client.post("/api/tickets", json=data)
    assert created.status_code == 201

    ticket_id = created.json()["id"]

    # Attempt to change the ticket's status.
    response = ticket_client.put(
        f"/api/tickets/{ticket_id}",
        json={**data, "status": "Resolved"}
    )

    assert response.status_code == 403

    # Confirm that the status was not changed.
    saved = ticket_client.get(f"/api/tickets/{ticket_id}")

    assert saved.json()["status"] == "Open"


def test_admin_can_manage_another_users_ticket(client, ticket_client):
    # Create a ticket belonging to the normal user.
    data = {
        "title": "Network problem",
        "description": "The office network is unavailable.",
        "category": "Network",
        "priority": "High"
    }

    created = ticket_client.post("/api/tickets", json=data)
    assert created.status_code == 201

    ticket_id = created.json()["id"]

    # Switch accounts using the shared test client.
    client.post("/api/logout")

    credentials = {
        "username": "admin_user",
        "password": "Testing123!"
    }

    assert client.post(
        "/api/register",
        json=credentials
    ).status_code == 201

    # Grant admin access directly in the temporary test database.
    # Public registration must continue creating normal users.
    session_generator = app.dependency_overrides[get_db]()
    db = next(session_generator)

    try:
        admin = db.scalar(
            select(User).where(User.username == "admin_user")
        )

        admin.role = "admin"
        db.commit()
    finally:
        session_generator.close()

    assert client.post(
        "/api/login",
        json=credentials
    ).status_code == 200

    # Admins should see the other user's ticket in their list.
    listed = client.get("/api/tickets")

    assert listed.status_code == 200
    assert ticket_id in [
        ticket["id"] for ticket in listed.json()
    ]

    # Admins can view the individual ticket.
    viewed = client.get(f"/api/tickets/{ticket_id}")
    assert viewed.status_code == 200

    # Admins can change its status.
    updated = client.put(
        f"/api/tickets/{ticket_id}",
        json={**data, "status": "Resolved"}
    )

    assert updated.status_code == 200

    # Verify that the change was saved.
    saved = client.get(f"/api/tickets/{ticket_id}")
    assert saved.json()["status"] == "Resolved"

    # Admins can also delete the ticket.
    deleted = client.delete(f"/api/tickets/{ticket_id}")
    assert deleted.status_code == 204

    assert client.get(
        f"/api/tickets/{ticket_id}"
    ).status_code == 404
