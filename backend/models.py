from datetime import datetime, timezone

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

# Define the database table used to store support tickets.
class Ticket(Base):
    __tablename__ = "tickets"

    # Unique identifier generated for each ticket.
    id: Mapped[int] = mapped_column(primary_key=True)

    # Link the ticket to the account that created it.
    # Older tickets may have no owner because they predate this feature.
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True
    )

    # Short summary of the reported problem.
    title: Mapped[str] = mapped_column(String(120))

    # Detailed explanation of the problem.
    description: Mapped[str] = mapped_column(Text)

    # Type of issue, such as Hardware or Software.
    category: Mapped[str] = mapped_column(String(30))

    # Urgency of the issue, such as Low, Medium or High.
    priority: Mapped[str] = mapped_column(String(10))

    # New tickets start with an Open status.
    status: Mapped[str] = mapped_column(
        String(20),
        default="Open"
    )

    # Record the creation time in UTC.
    # The function runs separately for each new ticket.
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )

# Store registered accounts in the users table.
class User(Base):
    __tablename__ = "users"

    # Generate a unique ID for each account.
    id: Mapped[int] = mapped_column(primary_key=True)

    # Prevent multiple accounts from using the same username.
    username: Mapped[str] = mapped_column(
        String(30),
        unique=True
    )

    # Store a password hash rather than the original password.
    password_hash: Mapped[str] = mapped_column(String(255))

    # New accounts receive normal user permissions.
    # Support staff permissions will be assigned separately.
    role: Mapped[str] = mapped_column(
        String(10),
        default="user"
    )