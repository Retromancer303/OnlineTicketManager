#!/bin/bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

# Install the backend runtime, web server and supporting tools.
apt-get update
apt-get install -y \
    python3-venv \
    python3-pip \
    git \
    nginx \
    curl \
    ca-certificates

# Install Node.js 22 for building React.
curl -fsSL https://deb.nodesource.com/setup_22.x \
    -o /tmp/nodesource_setup.sh

bash /tmp/nodesource_setup.sh
apt-get install -y nodejs

# Create an account to run FastAPI without root permissions.
if ! id ticketapp >/dev/null 2>&1; then
    useradd --system --user-group \
        --home-dir /var/lib/online-ticket-manager \
        --shell /usr/sbin/nologin ticketapp
fi

# Keep database files outside the source checkout.
install -d -o ticketapp -g ticketapp -m 750 \
    /var/lib/online-ticket-manager

# Download the application from the public repository.
git clone --branch main \
    '${repository_url}' \
    /opt/OnlineTicketManager

# Create the Python environment and install dependencies.
/usr/bin/python3 -m venv /opt/ticket-venv

/opt/ticket-venv/bin/python -m pip install \
    -r /opt/OnlineTicketManager/backend/requirements.txt

# Build the React frontend.
cd /opt/OnlineTicketManager/frontend
npm ci
npm run build

# Copy the built website into Nginx's web directory.
install -d -m 755 /var/www/online-ticket-manager
cp -a dist/. /var/www/online-ticket-manager/

# Generate a persistent secret without printing it.
# Keep the environment file outside the repository.
if [ ! -f /etc/online-ticket-manager.env ]; then
    (
        umask 077

        python3 - <<'PY' > /etc/online-ticket-manager.env
import secrets

print("SECRET_KEY=" + secrets.token_hex(32))
print(
    "DATABASE_URL="
    "sqlite:////var/lib/online-ticket-manager/tickets.db"
)
print("COOKIE_SECURE=false")
PY
    )
fi

# Run FastAPI as a background service on localhost only.
cat > /etc/systemd/system/ticketapp.service <<'EOF'
[Unit]
Description=OnlineTicketManager FastAPI backend
Wants=network-online.target
After=network-online.target

[Service]
User=ticketapp
Group=ticketapp
WorkingDirectory=/opt/OnlineTicketManager/backend
EnvironmentFile=/etc/online-ticket-manager.env
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/opt/ticket-venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

# Serve React and forward /api requests without removing /api.
cat > /etc/nginx/sites-available/online-ticket-manager <<'EOF'
server {
    listen 80 default_server;
    server_name _;

    root /var/www/online-ticket-manager;
    index index.html;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
EOF

# Enable this website instead of the default Nginx page.
rm -f /etc/nginx/sites-enabled/default

ln -sfn \
    /etc/nginx/sites-available/online-ticket-manager \
    /etc/nginx/sites-enabled/online-ticket-manager

# Check the configuration and start both services.
nginx -t

systemctl daemon-reload
systemctl enable --now ticketapp
systemctl enable nginx
systemctl restart nginx

# Verify that the API becomes available.
curl --fail \
    --retry 20 \
    --retry-connrefused \
    --retry-delay 3 \
    http://127.0.0.1/api/health