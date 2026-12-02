from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Define the input required when creating a ticket.
class TicketCreate(BaseModel):
    # Reject unexpected fields, such as a user-supplied ticket ID.
    model_config = ConfigDict(extra="forbid")

    # Require text within the specified length limits.
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=5000)

    # Accept only these category and priority values.
    category: Literal["Hardware", "Software", "Network", "Other"]
    priority: Literal["Low", "Medium", "High"]

    @field_validator("title", "description", mode="before")
    @classmethod
    def clean_text(cls, value):
        # Remove surrounding spaces before checking length limits.
        if isinstance(value, str):
            return value.strip()

        # Leave other types for Pydantic to validate.
        return value


# Define the information returned when displaying a ticket.
class TicketResponse(BaseModel):
    # Allow Pydantic to read fields from SQLAlchemy model objects.
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: str
    priority: str
    status: str
    created_at: datetime

# Reuse the creation fields and validation rules.
# Updating also requires an approved status.
class TicketUpdate(TicketCreate):
    status: Literal["Open", "In Progress", "Resolved"]

# Validate information submitted during registration.
class UserCreate(BaseModel):
    # Reject extra fields, including a submitted role.
    model_config = ConfigDict(extra="forbid")

    # Allow letters, numbers and underscores only.
    username: str = Field(
        min_length=3,
        max_length=30,
        pattern=r"^[a-zA-Z0-9_]+$"
    )

    # Apply password length limits without changing the password.
    password: str = Field(
        min_length=8,
        max_length=128
    )


# Define the account information safe to return to the client.
class UserResponse(BaseModel):
    # Read values from SQLAlchemy User objects.
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: str

# Validate information submitted when logging in.
class UserLogin(BaseModel):
    # Accept only the fields defined below.
    model_config = ConfigDict(extra="forbid")

    # Require a non-empty username within our account length limit.
    username: str = Field(
        min_length=1,
        max_length=30
    )

    # Require a non-empty password and limit input size.
    # Do not strip spaces or otherwise change the password.
    password: str = Field(
        min_length=1,
        max_length=128
    )