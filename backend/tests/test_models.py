from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from database import Base
from models import Ticket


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