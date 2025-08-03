import asyncio
import os
import re
import tempfile
from pathlib import Path
from typing import Dict, Optional, Tuple
import yt_dlp
from config.settings import settings


class YouTubeDownloader:
    """Handles YouTube video downloading and metadata extraction."""
    
    def __init__(self):
        self.download_path = Path(settings.youtube_download_path)
        self.download_path.mkdir(parents=True, exist_ok=True)
    
    async def download_video(self, url: str, task_id: str) -> Tuple[str, Dict]:
        """
        Download YouTube video and extract metadata.
        
        Args:
            url: YouTube video URL
            task_id: Unique task identifier
            
        Returns:
            Tuple of (audio_file_path, metadata)
        """
        loop = asyncio.get_event_loop()
        
        # Configure yt-dlp options
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': str(self.download_path / f'{task_id}.%(ext)s'),
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',
            }],
            'max_duration': settings.youtube_max_duration,
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }
        
        try:
            # Download video and extract metadata
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract info first
                info = await loop.run_in_executor(None, ydl.extract_info, url, False)
                
                # Download the video
                await loop.run_in_executor(None, ydl.download, [url])
                
                # Find the downloaded audio file
                audio_file = self._find_audio_file(task_id)
                
                if not audio_file:
                    raise Exception("Failed to download audio file")
                
                # Extract relevant metadata
                metadata = {
                    'title': info.get('title', 'Unknown Title'),
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', 'Unknown'),
                    'view_count': info.get('view_count', 0),
                    'description': info.get('description', '')[:500],  # Truncate
                    'upload_date': info.get('upload_date', ''),
                    'tags': info.get('tags', []),
                }
                
                return str(audio_file), metadata
                
        except Exception as e:
            raise Exception(f"Failed to download video: {str(e)}")
    
    def _find_audio_file(self, task_id: str) -> Optional[Path]:
        """Find the downloaded audio file by task ID."""
        for file_path in self.download_path.glob(f"{task_id}.*"):
            if file_path.suffix.lower() in ['.wav', '.mp3', '.m4a']:
                return file_path
        return None
    
    def cleanup_audio_file(self, task_id: str):
        """Clean up downloaded audio file."""
        audio_file = self._find_audio_file(task_id)
        if audio_file and audio_file.exists():
            try:
                audio_file.unlink()
            except Exception as e:
                print(f"Warning: Failed to cleanup audio file {audio_file}: {e}")
    
    def get_video_info(self, url: str) -> Dict:
        """Get video information without downloading."""
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, False)
                return {
                    'title': info.get('title', 'Unknown Title'),
                    'duration': info.get('duration', 0),
                    'uploader': info.get('uploader', 'Unknown'),
                    'view_count': info.get('view_count', 0),
                    'thumbnail': info.get('thumbnail', ''),
                }
        except Exception as e:
            raise Exception(f"Failed to get video info: {str(e)}")
    
    def validate_url(self, url: str) -> bool:
        """Validate if the URL is a valid YouTube URL."""
        youtube_patterns = [
            r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=[\w-]+',
            r'(?:https?://)?(?:www\.)?youtu\.be/[\w-]+',
            r'(?:https?://)?(?:www\.)?youtube\.com/embed/[\w-]+',
        ]
        
        return any(re.match(pattern, url) for pattern in youtube_patterns) 