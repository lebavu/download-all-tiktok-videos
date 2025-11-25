#!/bin/bash

# Quick deploy script - Chạy trên VPS
# Sử dụng: chmod +x quick-deploy.sh && ./quick-deploy.sh

set -e

echo "🚀 TikTok Downloader API - Quick Deploy"
echo "========================================"

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "❌ Please run as root or with sudo"
    exit 1
fi

# Get deployment directory
read -p "Enter deployment directory [/opt/tiktok-downloader]: " DEPLOY_DIR
DEPLOY_DIR=${DEPLOY_DIR:-/opt/tiktok-downloader}

# Get user
read -p "Enter user to run service [www-data]: " SERVICE_USER
SERVICE_USER=${SERVICE_USER:-www-data}

echo ""
echo "📦 Installing dependencies..."

# Update system
apt update
apt install -y python3 python3-pip python3-venv nginx

# Create directory
mkdir -p $DEPLOY_DIR
cd $DEPLOY_DIR

# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv and install
echo "📦 Installing Python packages..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Create systemd service
echo "⚙️  Creating systemd service..."
cat > /etc/systemd/system/tiktok-api.service << EOF
[Unit]
Description=TikTok Downloader API
After=network.target

[Service]
Type=simple
User=$SERVICE_USER
WorkingDirectory=$DEPLOY_DIR
Environment="PATH=$DEPLOY_DIR/venv/bin"
ExecStart=$DEPLOY_DIR/venv/bin/uvicorn api:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

StandardOutput=journal
StandardError=journal
SyslogIdentifier=tiktok-api

[Install]
WantedBy=multi-user.target
EOF

# Set permissions
chown -R $SERVICE_USER:$SERVICE_USER $DEPLOY_DIR

# Enable and start service
systemctl daemon-reload
systemctl enable tiktok-api
systemctl start tiktok-api

echo ""
echo "✅ Service created and started!"
echo ""
echo "📊 Service status:"
systemctl status tiktok-api --no-pager

echo ""
echo "🔧 Next steps:"
echo "1. Configure Nginx: cp nginx.conf.example /etc/nginx/sites-available/tiktok-api"
echo "2. Edit config: nano /etc/nginx/sites-available/tiktok-api"
echo "3. Enable site: ln -s /etc/nginx/sites-available/tiktok-api /etc/nginx/sites-enabled/"
echo "4. Test: nginx -t"
echo "5. Restart: systemctl restart nginx"
echo ""
echo "📝 Useful commands:"
echo "   - View logs: journalctl -u tiktok-api -f"
echo "   - Restart: systemctl restart tiktok-api"
echo "   - Status: systemctl status tiktok-api"

