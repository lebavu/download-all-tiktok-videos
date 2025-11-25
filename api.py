from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import uuid
from datetime import datetime
from tiktok_downloader import download_tiktok_video
import asyncio
from concurrent.futures import ThreadPoolExecutor

app = FastAPI(title="TikTok Downloader API", version="1.0.0")

# CORS middleware để React app có thể gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong production, nên chỉ định domain cụ thể
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store download tasks
download_tasks = {}
executor = ThreadPoolExecutor(max_workers=3)


class DownloadRequest(BaseModel):
    links: List[str]
    watermark: bool = False
    workers: int = 3


class DownloadResponse(BaseModel):
    task_id: str
    message: str
    total_links: int


class TaskStatus(BaseModel):
    task_id: str
    status: str
    total: int
    completed: int
    failed: int
    results: List[dict]


def download_videos_background(task_id: str, links: List[str], watermark: bool):
    """Background task để download videos"""
    results = []
    completed = 0
    failed = 0

    download_tasks[task_id] = {
        "status": "processing",
        "total": len(links),
        "completed": 0,
        "failed": 0,
        "results": []
    }

    for link in links:
        if link.strip():  # Skip empty lines
            result = download_tiktok_video(link.strip(), watermark)
            results.append(result)

            if result["status"] == "success":
                completed += 1
            else:
                failed += 1

            download_tasks[task_id]["completed"] = completed
            download_tasks[task_id]["failed"] = failed
            download_tasks[task_id]["results"] = results

    download_tasks[task_id]["status"] = "completed"


@app.get("/")
async def root():
    return {
        "message": "TikTok Downloader API",
        "version": "1.0.0",
        "endpoints": {
            "POST /api/download": "Download TikTok videos",
            "GET /api/status/{task_id}": "Get download status",
            "GET /api/videos": "List all downloaded videos",
            "GET /api/video/{username}/{video_id}": "Get specific video"
        }
    }


@app.post("/api/download", response_model=DownloadResponse)
async def download_videos(request: DownloadRequest, background_tasks: BackgroundTasks):
    """
    Download TikTok videos

    - **links**: List of TikTok video URLs
    - **watermark**: If True, download with watermark (default: False)
    - **workers**: Number of concurrent downloads (default: 3)
    """
    if not request.links:
        raise HTTPException(status_code=400, detail="Links list cannot be empty")

    # Generate task ID
    task_id = str(uuid.uuid4())

    # Start background download
    background_tasks.add_task(download_videos_background, task_id, request.links, request.watermark)

    return DownloadResponse(
        task_id=task_id,
        message="Download started",
        total_links=len(request.links)
    )


@app.get("/api/status/{task_id}", response_model=TaskStatus)
async def get_status(task_id: str):
    """Get download status for a task"""
    if task_id not in download_tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    task = download_tasks[task_id]
    return TaskStatus(
        task_id=task_id,
        status=task["status"],
        total=task["total"],
        completed=task["completed"],
        failed=task["failed"],
        results=task["results"]
    )


@app.get("/api/videos")
async def list_videos():
    """List all downloaded videos"""
    videos = []

    # Scan all folders
    for item in os.listdir("."):
        if os.path.isdir(item) and not item.startswith(".") and item != "venv" and item != "__pycache__":
            folder_path = item
            for file in os.listdir(folder_path):
                if file.endswith(".mp4"):
                    file_path = os.path.join(folder_path, file)
                    file_size = os.path.getsize(file_path)
                    videos.append({
                        "username": folder_path,
                        "video_id": file.replace(".mp4", ""),
                        "file_name": file,
                        "file_size": file_size,
                        "file_path": file_path
                    })

    return {"videos": videos, "total": len(videos)}


@app.get("/api/video/{username}/{video_id}")
async def get_video(username: str, video_id: str):
    """Get/download a specific video"""
    file_path = f"{username}/{video_id}.mp4"

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video not found")

    return FileResponse(
        file_path,
        media_type="video/mp4",
        filename=f"{video_id}.mp4"
    )


@app.delete("/api/video/{username}/{video_id}")
async def delete_video(username: str, video_id: str):
    """Delete a downloaded video"""
    file_path = f"{username}/{video_id}.mp4"

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video not found")

    try:
        os.remove(file_path)
        return {"message": "Video deleted successfully", "video_id": video_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting video: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

