from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response, Request, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, or_

from database import Base, engine, get_db
from typing import Literal
from sqlalchemy.exc import IntegrityError

from models import Ticket, User
from schemas import (
    TicketCreate,
    TicketResponse,
    TicketUpdate,
    UserCreate,
    UserResponse,
    UserLogin,
)
from security import hash_password

import os
import secrets

from starlette.middleware.sessions import SessionMiddleware

from security import verify_password

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create any missing tables when the application starts.
    # Existing tables and records are preserved.
    Base.metadata.create_all(bind=engine)

    yield


# Create the application and register its startup behaviour.
app = FastAPI(
    title="OnlineTicketManager",
    lifespan=lifespan
)

# Use a configured secret, or generate one for local development.
session_secret = os.getenv("SECRET_KEY") or secrets.token_hex(32)

# Configure the signed login cookie.
app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    same_site="strict",
    https_only=os.getenv("COOKIE_SECURE", "false").lower() == "true",
    max_age=8 * 60 * 60
)

# Check this hash when a submitted username does not exist.
dummy_password_hash = hash_password(secrets.token_urlsafe(32))


@app.get("/api/health")
def health():
    # Provide a simple check that the API is responding.
    return {"status": "ok"}

def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):
    # Read the signed-in user ID from the session cookie.
    user_id = request.session.get("user_id")

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Please log in"
        )

    # Load the account from the database.
    user = db.get(User, user_id)

    if user is None:
        request.session.clear()

        raise HTTPException(
            status_code=401,
            detail="Please log in"
        )

    return user

def get_accessible_ticket(
    ticket_id: int,
    db: Session,
    current_user: User
):
    # Retrieve the ticket directly from the database.
    ticket = db.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    # Allow access only to the owner or an admin.
    if (
        current_user.role != "admin"
        and ticket.owner_id != current_user.id
    ):
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    return ticket

@app.post(
    "/api/tickets",
    response_model=TicketResponse,
    status_code=201
)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Assign the ticket to the currently logged-in user.
    ticket = Ticket(
        **ticket_data.model_dump(),
        owner_id=current_user.id
    )

    # Save the ticket in a database transaction.
    db.add(ticket)
    db.commit()

    # Load generated values, including the ID and creation time.
    db.refresh(ticket)

    # TicketResponse controls the fields returned to the client.
    return ticket

@app.get(
    "/api/tickets",
    response_model=list[TicketResponse]
)
def get_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    search: str | None = Query(default=None, max_length=120),
    status: Literal["Open", "In Progress", "Resolved"] | None = None
):
    # Start with all tickets.
    query = select(Ticket)

    # Normal users can only see tickets they own.
    if current_user.role != "admin":
        query = query.where(
            Ticket.owner_id == current_user.id
        )

    if search is not None:
        # Remove surrounding spaces from the search term.
        term = search.strip()

        if term:
            # Treat wildcard characters as ordinary search text.
            term = (
                term.replace("/", "//")
                .replace("%", "/%")
                .replace("_", "/_")
            )

            # Search the title or description, ignoring letter case.
            query = query.where(
                or_(
                    Ticket.title.ilike(
                        f"%{term}%",
                        escape="/"
                    ),
                    Ticket.description.ilike(
                        f"%{term}%",
                        escape="/"
                    )
                )
            )

    # Apply the selected status when one is provided.
    if status is not None:
        query = query.where(Ticket.status == status)

    # Return matching tickets with the newest first.
    query = query.order_by(Ticket.id.desc())

    return db.scalars(query).all()

@app.get(
    "/api/tickets/{ticket_id}",
    response_model=TicketResponse
)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check that the ticket exists and this user can access it.
    ticket = get_accessible_ticket(
        ticket_id,
        db,
        current_user
    )

    # Stop and return HTTP 404 if no matching ticket exists.
    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    # Return the matching ticket.
    return ticket

@app.put(
    "/api/tickets/{ticket_id}",
    response_model=TicketResponse
)
def update_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check that the ticket exists and the user can access it.
    ticket = get_accessible_ticket(
        ticket_id,
        db,
        current_user
    )

    # Only admins can change the existing status.
    if (
        current_user.role != "admin"
        and ticket_data.status != ticket.status
    ):
        raise HTTPException(
            status_code=403,
            detail="Only admins can change ticket status"
        )

    # Update the validated ticket details.
    ticket.title = ticket_data.title
    ticket.description = ticket_data.description
    ticket.category = ticket_data.category
    ticket.priority = ticket_data.priority
    ticket.status = ticket_data.status

    db.commit()
    db.refresh(ticket)

    return ticket

@app.delete(
    "/api/tickets/{ticket_id}",
    status_code=204,
    response_class=Response
)
def delete_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check that the ticket exists and this user can access it.
    ticket = get_accessible_ticket(
        ticket_id,
        db,
        current_user
    )

    # Return 404 if the ticket does not exist.
    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    # Mark the ticket for deletion.
    db.delete(ticket)

    # Save the deletion to the database.
    db.commit()

    # Return an empty response to confirm success.
    return Response(status_code=204)

@app.post(
    "/api/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    # Check whether the username is already registered.
    existing_user = db.scalar(
        select(User).where(User.username == user_data.username)
    )

    if existing_user is not None:
        raise HTTPException(
            status_code=409,
            detail="Username unavailable"
        )

    # Hash the password before creating the database record.
    # Always assign the normal user role on the server.
    user = User(
        username=user_data.username,
        password_hash=hash_password(user_data.password),
        role="user"
    )

    db.add(user)

    try:
        # Save the new account.
        db.commit()
    except IntegrityError:
        # Two requests could attempt the same username at once.
        # The database uniqueness rule prevents duplicates.
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Username unavailable"
        )

    # Load the generated account ID.
    db.refresh(user)

    # UserResponse excludes the password hash from the response.
    return user

@app.post(
    "/api/login",
    response_model=UserResponse
)
def login(
    login_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    # Find the account using the submitted username.
    user = db.scalar(
        select(User).where(User.username == login_data.username)
    )

    # Check the real hash, or a dummy hash for an unknown account.
    stored_hash = (
        user.password_hash
        if user is not None
        else dummy_password_hash
    )

    password_correct = verify_password(
        login_data.password,
        stored_hash
    )

    # Return the same error for either invalid credential.
    if user is None or not password_correct:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    # Replace any previous session data with the signed-in user ID.
    request.session.clear()
    request.session["user_id"] = user.id

    # Return account details without the password hash.
    return user

@app.get(
    "/api/me",
    response_model=UserResponse
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    # Return the account belonging to the signed-in user.
    return current_user


@app.post(
    "/api/logout",
    status_code=204,
    response_class=Response
)
def logout(request: Request):
    # Clear the session and instruct the browser to remove its cookie.
    request.session.clear()

    return Response(status_code=204)