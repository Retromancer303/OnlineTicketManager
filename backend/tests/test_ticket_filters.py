# Tests for ticket search and status filtering.


def test_search_tickets(ticket_client):
    # Create two tickets with different descriptions.
    for title, description in [
        ("Office issue", "The printer will not start."),
        ("Laptop issue", "The screen is flickering.")
    ]:
        response = ticket_client.post(
            "/api/tickets",
            json={
                "title": title,
                "description": description,
                "category": "Hardware",
                "priority": "Medium"
            }
        )

        assert response.status_code == 201

    # Search should match descriptions, ignoring letter case.
    response = ticket_client.get(
        "/api/tickets",
        params={"search": "PRINTER"}
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Office issue"


def test_filter_tickets_by_status(ticket_client):
    # New tickets start with the Open status.
    response = ticket_client.post(
        "/api/tickets",
        json={
            "title": "Printer issue",
            "description": "The printer will not start.",
            "category": "Hardware",
            "priority": "Medium"
        }
    )

    assert response.status_code == 201

    # The ticket should appear under Open.
    opened = ticket_client.get(
        "/api/tickets",
        params={"status": "Open"}
    )

    assert opened.status_code == 200
    assert len(opened.json()) == 1

    # It should not appear under Resolved.
    resolved = ticket_client.get(
        "/api/tickets",
        params={"status": "Resolved"}
    )

    assert resolved.status_code == 200
    assert resolved.json() == []


def test_reject_invalid_status_filter(ticket_client):
    # Reject unsupported status values.
    response = ticket_client.get(
        "/api/tickets",
        params={"status": "Finished"}
    )

    assert response.status_code == 422


def test_search_preserves_ticket_ownership(client, ticket_client):
    # Create a ticket belonging to the first user.
    created = ticket_client.post(
        "/api/tickets",
        json={
            "title": "Private printer issue",
            "description": "A printer problem.",
            "category": "Hardware",
            "priority": "Low"
        }
    )

    assert created.status_code == 201

    # Switch to a second account.
    client.post("/api/logout")

    credentials = {
        "username": "search_user",
        "password": "Testing123!"
    }

    assert client.post(
        "/api/register", json=credentials
    ).status_code == 201

    assert client.post(
        "/api/login", json=credentials
    ).status_code == 200

    # Searching must not reveal another user's ticket.
    response = client.get(
        "/api/tickets",
        params={"search": "printer", "status": "Open"}
    )

    assert response.status_code == 200
    assert response.json() == []
