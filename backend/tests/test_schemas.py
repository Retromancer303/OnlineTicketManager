import pytest
from pydantic import ValidationError

from schemas import TicketCreate


def test_valid_ticket():
    # Create a ticket using valid input.
    ticket = TicketCreate(
        title="Printer broken",
        description="The printer will not turn on.",
        category="Hardware",
        priority="High"
    )

    assert ticket.title == "Printer broken"
    assert ticket.priority == "High"


def test_reject_blank_title():
    # A title containing only spaces should be rejected.
    with pytest.raises(ValidationError):
        TicketCreate(
            title="   ",
            description="The printer will not turn on.",
            category="Hardware",
            priority="High"
        )


def test_reject_invalid_priority():
    # Only the approved priority values should be accepted.
    with pytest.raises(ValidationError):
        TicketCreate(
            title="Printer broken",
            description="The printer will not turn on.",
            category="Hardware",
            priority="Urgent"
        )