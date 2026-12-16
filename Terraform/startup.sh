#!/bin/bash
# Can run at first boot and again after GitHub uploads a new release.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
trap 'echo "Server setup failed at line $LINENO" >&2' ERR

apt-get update
apt-get install -y python3-venv python3-pip nginx curl ca-certificates ec2-instance-connect

if ! id ticketapp >/dev/null 2>&1; then
    useradd --system --user-group --home-dir /var/lib/online-ticket-manager \
        --shell /usr/sbin/nologin ticketapp
fi
install -d -o ticketapp -g ticketapp -m 750 /var/lib/online-ticket-manager
install -d -m 755 /opt/OnlineTicketManager /var/www/online-ticket-manager

# Preserve the signing secret and database across application updates.
if [ ! -s /etc/online-ticket-manager.env ]; then
    (umask 077; python3 - <<'PY' > /etc/online-ticket-manager.env
import secrets
print('SECRET_KEY=' + secrets.token_hex(32))
print('DATABASE_URL=sqlite:////var/lib/online-ticket-manager/tickets.db')
print('COOKIE_SECURE=false')
PY
    )
fi
chmod 600 /etc/online-ticket-manager.env

cat > /etc/systemd/system/ticketapp.service <<'EOF'
[Unit]
Description=OnlineTicketManager API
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

cat > /etc/nginx/sites-available/online-ticket-manager <<'EOF'
server {
    listen 80 default_server;
    server_name _;
    root /var/www/online-ticket-manager;
    index index.html;
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    location / {
        try_files $uri $uri/ /index.html;
    }
}
EOF
rm -f /etc/nginx/sites-enabled/default
ln -sfn /etc/nginx/sites-available/online-ticket-manager /etc/nginx/sites-enabled/online-ticket-manager
nginx -t
systemctl daemon-reload
systemctl enable nginx
systemctl restart nginx

# The workflow uploads the tested backend and the prebuilt React files.
# At first boot these files may not have arrived yet.
if [ -f /opt/OnlineTicketManager/backend/main.py ]; then
    python3 -m venv /opt/ticket-venv
    /opt/ticket-venv/bin/python -m pip install -r /opt/OnlineTicketManager/backend/requirements.txt

    # Create missing tables, then migrate an older ticket database if necessary.
    cd /opt/OnlineTicketManager/backend
    set -a
    source /etc/online-ticket-manager.env
    set +a
    runuser -u ticketapp --preserve-environment -- /opt/ticket-venv/bin/python - <<'PY'
from sqlalchemy import inspect, text
from database import Base, engine
import models
Base.metadata.create_all(engine)
if 'owner_id' not in {column['name'] for column in inspect(engine).get_columns('tickets')}:
    with engine.begin() as connection:
        connection.execute(text('ALTER TABLE tickets ADD COLUMN owner_id INTEGER REFERENCES users(id)'))
PY
    systemctl enable ticketapp
    systemctl restart ticketapp
    curl --fail --retry 30 --retry-connrefused --retry-delay 2 http://127.0.0.1:8000/api/health
fi
