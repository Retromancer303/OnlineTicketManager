# Tests for creating, viewing, updating and deleting tickets.


def test_create_ticket(ticket_client):
    # Submit valid ticket information to the API.
    response = ticket_client.post(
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


def test_get_tickets_empty(ticket_client):
    # A new database should contain no tickets.
    response = ticket_client.get("/api/tickets")

    assert response.status_code == 200
    assert response.json() == []


def test_get_saved_ticket(ticket_client):
    # Create a ticket before requesting the list.
    created = ticket_client.post(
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
    response = ticket_client.get("/api/tickets")

    assert response.status_code == 200

    tickets = response.json()

    # Check that the created ticket appears in the list.
    assert len(tickets) == 1
    assert tickets[0]["id"] == created.json()["id"]
    assert tickets[0]["title"] == "Wi-Fi disconnected"


def test_get_one_ticket(ticket_client):
    # Create a ticket so we have an ID to request.
    created = ticket_client.post(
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
    response = ticket_client.get(f"/api/tickets/{ticket_id}")

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id
    assert response.json()["title"] == "Laptop screen flickering"


def test_get_missing_ticket(ticket_client):
    # Request an ID that does not exist.
    response = ticket_client.get("/api/tickets/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"


def test_update_ticket(ticket_client):
    # Create a ticket to update.
    created = ticket_client.post(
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
        "status": "Open",
    }

    response = ticket_client.put(
        f"/api/tickets/{ticket_id}",
        json=updated_data
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Open"

    # Retrieve the ticket again to confirm the update was saved.
    saved = ticket_client.get(f"/api/tickets/{ticket_id}")

    assert saved.status_code == 200

    for field, value in updated_data.items():
        assert saved.json()[field] == value


def test_update_missing_ticket(ticket_client):
    # Updating a ticket that does not exist should return 404.
    response = ticket_client.put(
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


def test_update_invalid_status(ticket_client):
    # Invalid status values should be rejected during validation.
    response = ticket_client.put(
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


def test_delete_ticket(ticket_client):
    # Create a ticket that we can delete.
    created = ticket_client.post(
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
    response = ticket_client.delete(f"/api/tickets/{ticket_id}")

    # HTTP 204 means success with no response body.
    assert response.status_code == 204
    assert response.content == b""

    # Confirm that the ticket can no longer be retrieved.
    missing = ticket_client.get(f"/api/tickets/{ticket_id}")

    assert missing.status_code == 404

    # Confirm that it is also absent from the ticket list.
    tickets = ticket_client.get("/api/tickets")

    assert tickets.json() == []


def test_delete_missing_ticket(ticket_client):
    # Deleting an unknown ticket should return 404.
    response = ticket_client.delete("/api/tickets/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"
