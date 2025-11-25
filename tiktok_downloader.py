import requests
from bs4 import BeautifulSoup
import os
from typing import Dict, Optional

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:107.0) Gecko/20100101 Firefox/107.4',
    'Content-Type': 'application/x-www-form-urlencoded',
    'Origin': 'https://tmate.cc',
    'Connection': 'keep-alive',
    'Referer': 'https://tmate.cc/',
}


def download_tiktok_video(link: str, watermark: bool = False) -> Dict[str, any]:
    """
    Download a TikTok video

    Args:
        link: TikTok video URL
        watermark: If True, download with watermark. If False, download without watermark.

    Returns:
        Dict with status, message, and file path if successful
    """
    try:
        with requests.Session() as s:
            # Get token from tmate.cc
            response = s.get("https://tmate.cc/", headers=headers)
            soup = BeautifulSoup(response.content, 'html.parser')
            token = soup.find("input", {"name": "token"})["value"]

            # Get download link
            data = {'url': link, 'token': token}
            response = s.post('https://tmate.cc/download', headers=headers, data=data)
            soup = BeautifulSoup(response.content, 'html.parser')

            # Find download link based on watermark preference
            download_container = soup.find(class_="downtmate-right is-desktop-only right")
            if not download_container:
                return {
                    "status": "error",
                    "message": "Could not find download container",
                    "link": link
                }

            links = download_container.find_all("a")
            if not links:
                return {
                    "status": "error",
                    "message": "Could not find download links",
                    "link": link
                }

            if watermark:
                download_link = links[3]["href"] if len(links) > 3 else links[0]["href"]
            else:
                download_link = links[0]["href"]

            # Download video
            response = requests.get(download_link, stream=True, headers=headers)
            response.raise_for_status()

            file_size = int(response.headers.get("content-length", 0))
            file_name = link.split("/")[-1]
            folder_name = link.split("/")[-3].replace("@", "")

            # Create folder if not exists
            if not os.path.exists(folder_name):
                os.makedirs(folder_name, exist_ok=True)

            file_path = f"{folder_name}/{file_name}.mp4"

            # Save video
            with open(file_path, 'wb') as video_file:
                for data in response.iter_content(chunk_size=1024):
                    video_file.write(data)

            return {
                "status": "success",
                "message": "Video downloaded successfully",
                "link": link,
                "file_path": file_path,
                "file_name": f"{file_name}.mp4",
                "folder_name": folder_name,
                "file_size": file_size
            }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "link": link
        }

