import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app


@pytest.fixture
def client():
    # Create a shared connection to a temporary database.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    # Create our tables in the temporary database.
    Base.metadata.create_all(engine)

    TestSession = sessionmaker(bind=engine)

    # Supply test sessions instead of the real database session.
    def override_get_db():
        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        # Provide an API client to each test that requests it.
        with TestClient(app) as test_client:
            yield test_client
    finally:
        # Restore normal behaviour after the test.
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()

@pytest.fixture
def ticket_client(client):
    # Register a normal account for ticket tests.
    credentials = {
        "username": "ticket_user",
        "password": "Testing123!"
    }

    registered = client.post("/api/register", json=credentials)
    assert registered.status_code == 201

    # Sign in so subsequent requests include the session cookie.
    logged_in = client.post("/api/login", json=credentials)
    assert logged_in.status_code == 200

    return client