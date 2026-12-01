import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app


@pytest.fixture
def client():
    # Keep one shared connection to a temporary in-memory database.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    # Create the tables in the temporary database.
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)

    # Replace the application's database session during this test.
    def override_get_db():
        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        # Remove the override and close the temporary database.
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def test_create_ticket(client):
    # Submit valid ticket information to the API.
    response = client.post(
        "/api/tickets",
        json={
            "title": "Printer broken",
            "description": "The printer will not turn on.",
            "category": "Hardware",
            "priority": "High"
        }
    )

    # A successful creation should return HTTP 201.
    assert response.status_code == 201

    # Check the returned ticket and its generated fields.
    ticket = response.json()

    assert ticket["id"] > 0
    assert ticket["title"] == "Printer broken"
    assert ticket["status"] == "Open"
    assert "created_at" in ticket

def test_get_tickets_empty(client):
    # A new database should contain no tickets.
    response = client.get("/api/tickets")

    assert response.status_code == 200
    assert response.json() == []


def test_get_saved_ticket(client):
    # Create a ticket before requesting the list.
    created = client.post(
        "/api/tickets",
        json={
            "title": "Wi-Fi disconnected",
            "description": "My laptop cannot connect to Wi-Fi.",
            "category": "Network",
            "priority": "Medium"
        }
    )

    assert created.status_code == 201

    # Request all saved tickets.
    response = client.get("/api/tickets")

    assert response.status_code == 200

    tickets = response.json()

    # Check that the created ticket appears in the list.
    assert len(tickets) == 1
    assert tickets[0]["id"] == created.json()["id"]
    assert tickets[0]["title"] == "Wi-Fi disconnected"

def test_get_one_ticket(client):
    # Create a ticket so we have an ID to request.
    created = client.post(
        "/api/tickets",
        json={
            "title": "Laptop screen flickering",
            "description": "The screen flickers when using the laptop.",
            "category": "Hardware",
            "priority": "Medium"
        }
    )

    assert created.status_code == 201
    ticket_id = created.json()["id"]

    # Request the individual ticket.
    response = client.get(f"/api/tickets/{ticket_id}")

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id
    assert response.json()["title"] == "Laptop screen flickering"


def test_get_missing_ticket(client):
    # Request an ID that does not exist.
    response = client.get("/api/tickets/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"

def test_update_ticket(client):
    # Create a ticket to update.
    created = client.post(
        "/api/tickets",
        json={
            "title": "Printer broken",
            "description": "The printer will not start.",
            "category": "Hardware",
            "priority": "Medium"
        }
    )

    assert created.status_code == 201
    ticket_id = created.json()["id"]

    # Submit the complete updated ticket details.
    updated_data = {
        "title": "Printer repaired",
        "description": "The power cable was replaced.",
        "category": "Hardware",
        "priority": "Low",
        "status": "Resolved"
    }

    response = client.put(
        f"/api/tickets/{ticket_id}",
        json=updated_data
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Resolved"

    # Retrieve the ticket again to confirm the update was saved.
    saved = client.get(f"/api/tickets/{ticket_id}")

    assert saved.status_code == 200

    for field, value in updated_data.items():
        assert saved.json()[field] == value


def test_update_missing_ticket(client):
    # Updating a ticket that does not exist should return 404.
    response = client.put(
        "/api/tickets/999",
        json={
            "title": "Missing ticket",
            "description": "This ticket does not exist.",
            "category": "Other",
            "priority": "Low",
            "status": "Open"
        }
    )

    assert response.status_code == 404


def test_update_invalid_status(client):
    # Invalid status values should be rejected during validation.
    response = client.put(
        "/api/tickets/999",
        json={
            "title": "Printer broken",
            "description": "The printer will not start.",
            "category": "Hardware",
            "priority": "High",
            "status": "Finished"
        }
    )

    assert response.status_code == 422

def test_delete_ticket(client):
    # Create a ticket that we can delete.
    created = client.post(
        "/api/tickets",
        json={
            "title": "Old support request",
            "description": "This request is no longer needed.",
            "category": "Other",
            "priority": "Low"
        }
    )

    assert created.status_code == 201
    ticket_id = created.json()["id"]

    # Delete the ticket.
    response = client.delete(f"/api/tickets/{ticket_id}")

    # HTTP 204 means success with no response body.
    assert response.status_code == 204
    assert response.content == b""

    # Confirm that the ticket can no longer be retrieved.
    missing = client.get(f"/api/tickets/{ticket_id}")

    assert missing.status_code == 404

    # Confirm that it is also absent from the ticket list.
    tickets = client.get("/api/tickets")

    assert tickets.json() == []


def test_delete_missing_ticket(client):
    # Deleting an unknown ticket should return 404.
    response = client.delete("/api/tickets/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"