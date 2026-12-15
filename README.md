# OnlineTicketManager

OnlineTicketManager is a cloud-based IT support ticket system. Users can register, log in and manage their own tickets. Admins can manage all tickets and update their status.

## Features

- Account registration, login and logout.
- Create, view, edit and delete tickets.
- Search tickets by title or description.
- Filter tickets by status.
- Ticket categories and priorities.
- Ownership checks and admin permissions.
- Password hashing and signed login cookies.

## Technology Stack

- **Frontend:** React, Vite and Bootstrap.
- **Backend:** Python, FastAPI and SQLAlchemy.
- **Database:** SQLite.
- **Testing:** pytest.
- **Deployment:** AWS EC2, Terraform, Nginx and systemd.

## Requirements

For local development:

- Python 3.12.
- Node.js 22.12 or later compatible version.
- npm.

For cloud deployment:

- Terraform.
- An AWS account with credentials configured.
- The application source in a public GitHub repository.

## Project Structure

- `backend/` — API, database models, authentication and validation.
- `backend/tests/` — automated backend tests.
- `frontend/` — React interface.
- `Terraform/` — AWS infrastructure and startup script.

## Local Setup

Clone the repository and open its folder in VS Code.

### Backend

Run these commands from the project root in PowerShell:

```powershell
py -3.12 -m venv .venv

.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

cd backend

..\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

The database and tables are created automatically when the backend starts.

API documentation:

http://127.0.0.1:8000/docs

### Frontend

Open a second terminal at the project root:

```powershell
cd frontend
npm ci
npm run dev
```

Open the address printed by Vite, normally:

http://localhost:5173

Keep both servers running. Vite forwards `/api` requests to the backend on port 8000.

## Using the Application

1. Register an account.
2. Log in.
3. Select **New ticket** and enter its details.
4. Use **Edit** to update a ticket.
5. Search or filter the ticket list.
6. Use **Delete** and confirm to remove a ticket.
7. Select **Log out** when finished.

Normal users can access only their own tickets. Admins can access all tickets and change their status between **Open**, **In Progress** and **Resolved**.

## Granting Admin Access

Register the account first, then run this command from `backend`, replacing `USERNAME`:

```powershell
..\.venv\Scripts\python.exe make_admin.py USERNAME
```

Public registration always creates a normal user account.

## Testing

From `backend`:

```powershell
..\.venv\Scripts\python.exe -m pytest -q
```

Tests cover authentication, validation, ticket operations, ownership, admin permissions and filtering. API tests use a temporary database.

To check the frontend production build, run from `frontend`:

```powershell
npm run build
```

## Existing Database Update

If your local database was created before ticket ownership was added, stop the backend and run from `backend`:

```powershell
..\.venv\Scripts\python.exe migrate_ticket_owner.py
```

This adds the ownership column without deleting existing records. Older tickets without an owner are accessible only to admins.

New installations do not need this migration.

## AWS Deployment

From the `Terraform` folder:

```powershell
terraform init
terraform fmt
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
```

When prompted for `repository_url`, enter the public HTTPS URL of the application repository.

Review the plan before applying because AWS resources may incur charges.

The startup script:

- Installs Python, Node.js and Nginx.
- Clones the repository's `main` branch.
- Installs backend dependencies and builds React.
- Creates a persistent session-signing secret.
- Starts FastAPI through systemd.
- Serves React through Nginx and forwards API requests.

Terraform outputs the application URL. Initial setup may take several minutes after the instance launches.

This configuration assumes a default VPC with suitable public networking in the selected region.

## Cloud Configuration

The startup script stores configuration in:

```text
/etc/online-ticket-manager.env
```

The cloud database is stored at:

```text
/var/lib/online-ticket-manager/tickets.db
```

FastAPI runs on `127.0.0.1:8000`. Only Nginx is exposed through HTTP.

For cloud admin access, connect through EC2 Instance Connect and run:

```bash
cd /opt/OnlineTicketManager/backend
sudo /opt/ticket-venv/bin/python make_admin.py USERNAME
```

The default database location differs from the cloud location, so that command must use the configured environment:

```bash
sudo bash -c 'set -a; source /etc/online-ticket-manager.env; set +a; cd /opt/OnlineTicketManager/backend; /opt/ticket-venv/bin/python make_admin.py USERNAME'
```

Replace `USERNAME` with an existing registered account.

## Deployment Notes

- The startup script performs the initial installation; it does not automatically deploy later commits.
- CI/CD integration is still to be configured and verified.
- Initial deployment uses HTTP. Configure HTTPS and set `COOKIE_SECURE=true` before using real credentials.
- The database survives service restarts, but instance replacement or destruction can remove it. Back it up first.
- Local development generates a new signing secret on backend restart unless `SECRET_KEY` is configured, so existing logins may expire.

## Troubleshooting

Check cloud startup logs:

```bash
sudo tail -n 100 /var/log/cloud-init-output.log
```

Check the backend service:

```bash
sudo systemctl status ticketapp
sudo journalctl -u ticketapp -n 100 --no-pager
```

Check Nginx:

```bash
sudo nginx -t
sudo systemctl status nginx
```

## Files Excluded From Git

Do not commit virtual environments, installed dependencies, database files, secrets, private keys or Terraform state. Keep `.gitignore` configured for these files.