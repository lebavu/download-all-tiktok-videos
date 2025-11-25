# Hướng dẫn Deploy TikTok Downloader API lên VPS

## Yêu cầu
- VPS với Ubuntu/Debian (hoặc Linux distro tương tự)
- Python 3.6+ đã được cài đặt
- Quyền root hoặc sudo
- Domain name (tùy chọn, cho HTTPS)

## Bước 1: Chuẩn bị VPS

### 1.1. Cập nhật hệ thống
```bash
sudo apt update
sudo apt upgrade -y
```

### 1.2. Cài đặt Python và pip (nếu chưa có)
```bash
sudo apt install python3 python3-pip python3-venv -y
```

### 1.3. Cài đặt Nginx (cho reverse proxy)
```bash
sudo apt install nginx -y
```

## Bước 2: Upload code lên VPS

### Cách 1: Sử dụng Git
```bash
# Trên VPS
cd /opt
sudo git clone <your-repo-url> tiktok-downloader
cd tiktok-downloader
```

### Cách 2: Sử dụng SCP (từ máy local)
```bash
# Từ máy local
scp -r /Users/levu/Downloads/Download-All-Tiktok-Videos-main user@your-vps-ip:/opt/tiktok-downloader
```

### Cách 3: Sử dụng rsync
```bash
rsync -avz --exclude 'venv' --exclude '__pycache__' \
  /Users/levu/Downloads/Download-All-Tiktok-Videos-main/ \
  user@your-vps-ip:/opt/tiktok-downloader/
```

## Bước 3: Cài đặt trên VPS

### 3.1. Tạo virtual environment
```bash
cd /opt/tiktok-downloader
python3 -m venv venv
source venv/bin/activate
```

### 3.2. Cài đặt dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3. Tạo thư mục cho videos (nếu cần)
```bash
mkdir -p /opt/tiktok-downloader/videos
chmod 755 /opt/tiktok-downloader/videos
```

## Bước 4: Tạo Systemd Service

Tạo file service để API tự động chạy khi khởi động:

```bash
sudo nano /etc/systemd/system/tiktok-api.service
```

Nội dung file:
```ini
[Unit]
Description=TikTok Downloader API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/tiktok-downloader
Environment="PATH=/opt/tiktok-downloader/venv/bin"
ExecStart=/opt/tiktok-downloader/venv/bin/uvicorn api:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Lưu ý:** Thay `www-data` bằng user của bạn nếu cần.

### Khởi động service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable tiktok-api
sudo systemctl start tiktok-api
sudo systemctl status tiktok-api
```

### Các lệnh quản lý:
```bash
# Xem logs
sudo journalctl -u tiktok-api -f

# Restart service
sudo systemctl restart tiktok-api

# Stop service
sudo systemctl stop tiktok-api
```

## Bước 5: Cấu hình Nginx (Reverse Proxy)

### 5.1. Tạo Nginx config
```bash
sudo nano /etc/nginx/sites-available/tiktok-api
```

Nội dung:
```nginx
server {
    listen 80;
    server_name your-domain.com;  # Thay bằng domain hoặc IP của bạn

    client_max_body_size 100M;  # Cho phép upload file lớn

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support (nếu cần)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

### 5.2. Enable site
```bash
sudo ln -s /etc/nginx/sites-available/tiktok-api /etc/nginx/sites-enabled/
sudo nginx -t  # Kiểm tra config
sudo systemctl restart nginx
```

## Bước 6: Cấu hình Firewall

### 6.1. UFW (Ubuntu Firewall)
```bash
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable
```

### 6.2. Hoặc iptables
```bash
sudo iptables -A INPUT -p tcp --dport 22 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 80 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 443 -j ACCEPT
sudo iptables -A INPUT -j DROP
```

## Bước 7: SSL/HTTPS với Let's Encrypt (Tùy chọn)

### 7.1. Cài đặt Certbot
```bash
sudo apt install certbot python3-certbot-nginx -y
```

### 7.2. Lấy SSL certificate
```bash
sudo certbot --nginx -d your-domain.com
```

### 7.3. Auto-renewal (tự động gia hạn)
```bash
sudo certbot renew --dry-run
```

## Bước 8: Cấu hình Production (Tùy chọn)

### 8.1. Sử dụng Gunicorn với Uvicorn workers

Cài đặt Gunicorn:
```bash
pip install gunicorn
```

Cập nhật systemd service:
```ini
ExecStart=/opt/tiktok-downloader/venv/bin/gunicorn api:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### 8.2. Tạo file .env cho config

Tạo file `.env`:
```bash
nano /opt/tiktok-downloader/.env
```

Nội dung:
```
WORKERS=4
HOST=0.0.0.0
PORT=8000
MAX_WORKERS=10
```

### 8.3. Logging

Tạo thư mục logs:
```bash
mkdir -p /opt/tiktok-downloader/logs
chmod 755 /opt/tiktok-downloader/logs
```

## Bước 9: Monitoring (Tùy chọn)

### 9.1. Cài đặt PM2 (Alternative)
```bash
npm install -g pm2
pm2 start "uvicorn api:app --host 0.0.0.0 --port 8000" --name tiktok-api
pm2 save
pm2 startup
```

### 9.2. Cài đặt Supervisor (Alternative)
```bash
sudo apt install supervisor -y
sudo nano /etc/supervisor/conf.d/tiktok-api.conf
```

Nội dung:
```ini
[program:tiktok-api]
command=/opt/tiktok-downloader/venv/bin/uvicorn api:app --host 0.0.0.0 --port 8000
directory=/opt/tiktok-downloader
user=www-data
autostart=true
autorestart=true
stderr_logfile=/var/log/tiktok-api.err.log
stdout_logfile=/var/log/tiktok-api.out.log
```

Khởi động:
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start tiktok-api
```

## Bước 10: Kiểm tra

### 10.1. Test API
```bash
curl http://localhost:8000/
curl http://your-domain.com/
```

### 10.2. Kiểm tra service
```bash
sudo systemctl status tiktok-api
sudo systemctl status nginx
```

### 10.3. Xem logs
```bash
sudo journalctl -u tiktok-api -n 50
sudo tail -f /var/log/nginx/error.log
```

## Troubleshooting

### API không chạy
```bash
# Kiểm tra logs
sudo journalctl -u tiktok-api -f

# Kiểm tra port
sudo netstat -tlnp | grep 8000

# Test thủ công
cd /opt/tiktok-downloader
source venv/bin/activate
python api.py
```

### Nginx không hoạt động
```bash
# Kiểm tra config
sudo nginx -t

# Xem logs
sudo tail -f /var/log/nginx/error.log

# Restart
sudo systemctl restart nginx
```

### Permission issues
```bash
# Fix permissions
sudo chown -R www-data:www-data /opt/tiktok-downloader
sudo chmod -R 755 /opt/tiktok-downloader
```

## Security Best Practices

1. **Firewall**: Chỉ mở các port cần thiết
2. **SSL**: Luôn sử dụng HTTPS trong production
3. **Rate Limiting**: Thêm rate limiting cho API
4. **Authentication**: Thêm API key hoặc JWT nếu cần
5. **CORS**: Giới hạn CORS origins trong production
6. **Environment Variables**: Không hardcode secrets

## Cập nhật code mới

```bash
cd /opt/tiktok-downloader
git pull  # Nếu dùng git
# Hoặc upload code mới

source venv/bin/activate
pip install -r requirements.txt  # Nếu có dependencies mới
sudo systemctl restart tiktok-api
```

## Backup

```bash
# Backup code
tar -czf tiktok-api-backup-$(date +%Y%m%d).tar.gz /opt/tiktok-downloader

# Backup videos
tar -czf videos-backup-$(date +%Y%m%d).tar.gz /opt/tiktok-downloader/*/
```

## Tài nguyên

- **Systemd**: https://www.freedesktop.org/software/systemd/man/systemd.service.html
- **Nginx**: https://nginx.org/en/docs/
- **Let's Encrypt**: https://letsencrypt.org/
- **FastAPI Deployment**: https://fastapi.tiangolo.com/deployment/

