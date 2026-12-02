from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from database import Base
from models import Ticket, User


def test_save_ticket():
    # Use a temporary database held in memory.
    # This keeps the test separate from our real database.
    engine = create_engine("sqlite:///:memory:")

    # Create the tables defined by our models.
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        # Create a ticket with example information.
        ticket = Ticket(
            title="Printer not working",
            description="The office printer will not turn on.",
            category="Hardware",
            priority="High"
        )

        # Add the ticket and save the transaction.
        db.add(ticket)
        db.commit()

        # Retrieve the saved ticket from the database.
        saved_ticket = db.scalar(
            select(Ticket).where(Ticket.id == ticket.id)
        )

        # Check that its details and default status are correct.
        assert saved_ticket is not None
        assert saved_ticket.title == "Printer not working"
        assert saved_ticket.status == "Open"

def test_save_user():
    # Create a separate temporary database for this test.
    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    with Session(engine) as db:
        # Use a placeholder hash to test database storage.
        # Actual password hashing will be implemented later.
        user = User(
            username="sean",
            password_hash="example_hash"
        )

        db.add(user)
        db.commit()

        # Save the generated ID before closing the session.
        user_id = user.id

    # Use a new session to confirm the record was persisted.
    with Session(engine) as db:
        saved_user = db.get(User, user_id)

        assert saved_user is not None
        assert saved_user.username == "sean"
        assert saved_user.password_hash == "example_hash"

        # New accounts should receive the normal user role.
        assert saved_user.role == "user"

    engine.dispose()