import argparse

from sqlalchemy import select

from database import SessionLocal
from models import User


def main():
    # Read the username supplied in the terminal.
    parser = argparse.ArgumentParser(
        description="Grant admin access to an existing account."
    )
    parser.add_argument("username")

    args = parser.parse_args()

    with SessionLocal() as db:
        # Find the registered account.
        user = db.scalar(
            select(User).where(User.username == args.username)
        )

        if user is None:
            raise SystemExit(
                "Account not found. Register the account first."
            )

        # Grant admin permissions and save the change.
        user.role = "admin"
        db.commit()

        print(f"Admin access granted to {user.username}.")


# Run only when this file is executed directly.
if __name__ == "__main__":
    main()