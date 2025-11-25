#!/bin/bash

# Script tự động deploy TikTok Downloader API lên VPS
# Sử dụng: ./deploy.sh user@vps-ip:/opt/tiktok-downloader

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check arguments
if [ -z "$1" ]; then
    echo -e "${RED}Usage: ./deploy.sh user@vps-ip:/path/to/deploy${NC}"
    echo "Example: ./deploy.sh root@192.168.1.100:/opt/tiktok-downloader"
    exit 1
fi

DEPLOY_PATH=$1
REMOTE_HOST=$(echo $DEPLOY_PATH | cut -d: -f1)
REMOTE_DIR=$(echo $DEPLOY_PATH | cut -d: -f2)

echo -e "${GREEN}Starting deployment to ${REMOTE_HOST}${NC}"

# Step 1: Upload code
echo -e "${YELLOW}Step 1: Uploading code...${NC}"
rsync -avz --exclude 'venv' \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude '.git' \
    --exclude 'errors.txt' \
    --exclude '*.mp4' \
    --exclude '@*/' \
    ./ ${DEPLOY_PATH}/

# Step 2: Install dependencies
echo -e "${YELLOW}Step 2: Installing dependencies...${NC}"
ssh ${REMOTE_HOST} << EOF
    cd ${REMOTE_DIR}
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
EOF

# Step 3: Create systemd service
echo -e "${YELLOW}Step 3: Creating systemd service...${NC}"
ssh ${REMOTE_HOST} << EOF
    sudo tee /etc/systemd/system/tiktok-api.service > /dev/null << SERVICE
[Unit]
Description=TikTok Downloader API
After=network.target

[Service]
Type=simple
User=\$(whoami)
WorkingDirectory=${REMOTE_DIR}
Environment="PATH=${REMOTE_DIR}/venv/bin"
ExecStart=${REMOTE_DIR}/venv/bin/uvicorn api:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
SERVICE

    sudo systemctl daemon-reload
    sudo systemctl enable tiktok-api
    sudo systemctl restart tiktok-api
EOF

echo -e "${GREEN}Deployment completed!${NC}"
echo -e "${YELLOW}Check status: ssh ${REMOTE_HOST} 'sudo systemctl status tiktok-api'${NC}"

