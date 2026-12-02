from sqlalchemy import inspect, text

from database import engine


# Check the existing tickets table before changing it.
inspector = inspect(engine)

if not inspector.has_table("tickets"):
    print("No tickets table yet. Starting the app will create it.")
else:
    columns = inspector.get_columns("tickets")

    if any(column["name"] == "owner_id" for column in columns):
        print("The owner_id column already exists.")
    else:
        # Add the ownership column without deleting existing records.
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE tickets "
                    "ADD COLUMN owner_id INTEGER REFERENCES users(id)"
                )
            )

        print("Added owner_id. Existing tickets and accounts were preserved.")