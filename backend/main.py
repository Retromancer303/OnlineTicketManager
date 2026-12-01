from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import select

from database import Base, engine, get_db
from models import Ticket
from schemas import TicketCreate, TicketResponse, TicketUpdate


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


@app.get("/api/health")
def health():
    # Provide a simple check that the API is responding.
    return {"status": "ok"}


@app.post(
    "/api/tickets",
    response_model=TicketResponse,
    status_code=201
)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db)
):
    # FastAPI validates the request using TicketCreate.
    # Convert the validated data into a database model.
    ticket = Ticket(**ticket_data.model_dump())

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
def get_tickets(db: Session = Depends(get_db)):
    # Select all tickets, showing the newest IDs first.
    query = select(Ticket).order_by(Ticket.id.desc())

    # Execute the query and collect the Ticket objects.
    tickets = db.scalars(query).all()

    # Convert the records into the response format.
    return tickets

@app.get(
    "/api/tickets/{ticket_id}",
    response_model=TicketResponse
)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db)
):
    # Find the ticket using its primary key.
    ticket = db.get(Ticket, ticket_id)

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
    db: Session = Depends(get_db)
):
    # Find the existing ticket.
    ticket = db.get(Ticket, ticket_id)

    # Return 404 if the ticket does not exist.
    if ticket is None:
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    # Copy the validated input into the database object.
    ticket.title = ticket_data.title
    ticket.description = ticket_data.description
    ticket.category = ticket_data.category
    ticket.priority = ticket_data.priority
    ticket.status = ticket_data.status

    # Save the changes and reload the ticket.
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
    db: Session = Depends(get_db)
):
    # Find the ticket using its ID.
    ticket = db.get(Ticket, ticket_id)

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