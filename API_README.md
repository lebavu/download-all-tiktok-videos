# TikTok Downloader API

API server để download TikTok videos, có thể sử dụng với React app hoặc bất kỳ frontend nào.

## Cài đặt

1. Cài đặt dependencies:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

## Chạy API Server

```bash
source venv/bin/activate
python api.py
```

Hoặc sử dụng uvicorn trực tiếp:
```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

API sẽ chạy tại: `http://localhost:8000`

## API Documentation

Sau khi chạy server, truy cập:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Endpoints

### 1. POST /api/download
Download TikTok videos

**Request Body:**
```json
{
  "links": [
    "https://www.tiktok.com/@username/video/1234567890",
    "https://www.tiktok.com/@username/video/0987654321"
  ],
  "watermark": false,
  "workers": 3
}
```

**Response:**
```json
{
  "task_id": "uuid-here",
  "message": "Download started",
  "total_links": 2
}
```

### 2. GET /api/status/{task_id}
Kiểm tra trạng thái download

**Response:**
```json
{
  "task_id": "uuid-here",
  "status": "processing" | "completed",
  "total": 2,
  "completed": 1,
  "failed": 0,
  "results": [
    {
      "status": "success",
      "message": "Video downloaded successfully",
      "link": "https://...",
      "file_path": "username/video_id.mp4",
      "file_name": "video_id.mp4",
      "folder_name": "username",
      "file_size": 1234567
    }
  ]
}
```

### 3. GET /api/videos
List tất cả videos đã download

**Response:**
```json
{
  "videos": [
    {
      "username": "username",
      "video_id": "1234567890",
      "file_name": "1234567890.mp4",
      "file_size": 1234567,
      "file_path": "username/1234567890.mp4"
    }
  ],
  "total": 1
}
```

### 4. GET /api/video/{username}/{video_id}
Download/stream video cụ thể

**Example:**
```
GET /api/video/jkt48.official/7264964200836140294
```

### 5. DELETE /api/video/{username}/{video_id}
Xóa video đã download

## Sử dụng với React

### Ví dụ với fetch:

```javascript
// Download videos
const downloadVideos = async (links, watermark = false) => {
  const response = await fetch('http://localhost:8000/api/download', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      links: links,
      watermark: watermark,
      workers: 3
    })
  });

  const data = await response.json();
  return data.task_id;
};

// Check status
const checkStatus = async (taskId) => {
  const response = await fetch(`http://localhost:8000/api/status/${taskId}`);
  return await response.json();
};

// Get video list
const getVideos = async () => {
  const response = await fetch('http://localhost:8000/api/videos');
  return await response.json();
};

// Download specific video
const downloadVideo = (username, videoId) => {
  window.open(`http://localhost:8000/api/video/${username}/${videoId}`);
};
```

### Ví dụ với axios:

```javascript
import axios from 'axios';

const API_BASE = 'http://localhost:8000/api';

// Download videos
const downloadVideos = async (links, watermark = false) => {
  const { data } = await axios.post(`${API_BASE}/download`, {
    links,
    watermark,
    workers: 3
  });
  return data.task_id;
};

// Poll status
const pollStatus = async (taskId, onUpdate) => {
  const interval = setInterval(async () => {
    const { data } = await axios.get(`${API_BASE}/status/${taskId}`);
    onUpdate(data);

    if (data.status === 'completed') {
      clearInterval(interval);
    }
  }, 1000);
};
```

### React Component Example:

```jsx
import React, { useState } from 'react';
import axios from 'axios';

const TikTokDownloader = () => {
  const [links, setLinks] = useState('');
  const [taskId, setTaskId] = useState(null);
  const [status, setStatus] = useState(null);
  const [watermark, setWatermark] = useState(false);

  const handleDownload = async () => {
    const linkArray = links.split('\n').filter(link => link.trim());

    const { data } = await axios.post('http://localhost:8000/api/download', {
      links: linkArray,
      watermark: watermark,
      workers: 3
    });

    setTaskId(data.task_id);

    // Poll status
    const interval = setInterval(async () => {
      const { data: statusData } = await axios.get(
        `http://localhost:8000/api/status/${data.task_id}`
      );
      setStatus(statusData);

      if (statusData.status === 'completed') {
        clearInterval(interval);
      }
    }, 1000);
  };

  return (
    <div>
      <textarea
        value={links}
        onChange={(e) => setLinks(e.target.value)}
        placeholder="Paste TikTok links (one per line)"
        rows={10}
      />
      <label>
        <input
          type="checkbox"
          checked={watermark}
          onChange={(e) => setWatermark(e.target.checked)}
        />
        Download with watermark
      </label>
      <button onClick={handleDownload}>Download</button>

      {status && (
        <div>
          <p>Status: {status.status}</p>
          <p>Progress: {status.completed}/{status.total}</p>
          <p>Failed: {status.failed}</p>
        </div>
      )}
    </div>
  );
};

export default TikTokDownloader;
```

## CORS

API đã được cấu hình CORS để cho phép tất cả origins. Trong production, nên chỉ định domain cụ thể:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://yourdomain.com"],
    ...
)
```

## Lưu ý

- Videos được lưu trong thư mục theo username
- File được đặt tên theo video ID
- Download chạy background, sử dụng task_id để theo dõi tiến trình
- Có thể poll status endpoint để cập nhật real-time

