import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


# Store the local database in the same folder as this file.
database_path = Path(__file__).resolve().parent / "tickets.db"

# Use the configured database URL, or SQLite if none is provided.
# This lets us switch to PostgreSQL later without changing this code.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{database_path.as_posix()}"
)

# Additional connection settings are empty by default.
connect_args = {}

# Allow SQLite connections to be used across the API's threads.
# This setting is only needed for SQLite.
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

# Create the engine that manages database connections.
engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args
)

# Create a factory for database sessions.
# Each session lets us query and save database records.
SessionLocal = sessionmaker(bind=engine)


# Database models will inherit from this class.
# SQLAlchemy uses it to keep track of our table definitions.
class Base(DeclarativeBase):
    pass


# Provide a database session to an API request.
def get_db():
    # Open a session and automatically close it afterwards.
    with SessionLocal() as db:
        # Give the session to the request.
        # Execution resumes here when the request finishes.
        yield db