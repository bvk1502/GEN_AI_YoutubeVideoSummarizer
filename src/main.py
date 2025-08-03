import asyncio
import uuid
from datetime import datetime
from typing import Dict, Optional
import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from models import SummaryRequest, SummaryResponse, TaskStatusResponse, HealthResponse, TaskStatus
from youtube_downloader import YouTubeDownloader
from transcription import TranscriptionService
from summarizer import SummarizerService


class YouTubeSummarizer:
    """Main application class for YouTube video summarization."""
    
    def __init__(self):
        self.app = FastAPI(
            title="YouTube Video Summarizer",
            description="Summarize YouTube videos using open-source LLMs",
            version="1.0.0"
        )
        
        # Initialize services
        self.youtube_downloader = YouTubeDownloader()
        self.transcription_service = TranscriptionService()
        self.summarizer_service = SummarizerService()
        
        # Task storage (in production, use Redis or database)
        self.tasks: Dict[str, SummaryResponse] = {}
        
        # Setup routes and middleware
        self._setup_middleware()
        self._setup_routes()
    
    def _setup_middleware(self):
        """Setup CORS and other middleware."""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    def _setup_routes(self):
        """Setup API routes."""
        
        @self.app.post("/summarize", response_model=SummaryResponse)
        async def create_summary(request: SummaryRequest, background_tasks: BackgroundTasks):
            """Create a new summarization task."""
            # Validate URL
            if not self.youtube_downloader.validate_url(str(request.url)):
                raise HTTPException(status_code=400, detail="Invalid YouTube URL")
            
            # Create task
            task_id = str(uuid.uuid4())
            task = SummaryResponse(
                task_id=task_id,
                status=TaskStatus.PENDING,
                url=str(request.url),
                created_at=datetime.now()
            )
            
            self.tasks[task_id] = task
            
            # Start background processing
            background_tasks.add_task(
                self._process_summary_task,
                task_id,
                request
            )
            
            return task
        
        @self.app.get("/status/{task_id}", response_model=TaskStatusResponse)
        async def get_task_status(task_id: str):
            """Get task status and progress."""
            if task_id not in self.tasks:
                raise HTTPException(status_code=404, detail="Task not found")
            
            task = self.tasks[task_id]
            
            # Calculate progress based on status
            progress_map = {
                TaskStatus.PENDING: 0.0,
                TaskStatus.DOWNLOADING: 0.2,
                TaskStatus.TRANSCRIBING: 0.5,
                TaskStatus.SUMMARIZING: 0.8,
                TaskStatus.COMPLETED: 1.0,
                TaskStatus.FAILED: 0.0,
            }
            
            return TaskStatusResponse(
                task_id=task_id,
                status=task.status,
                progress=progress_map.get(task.status, 0.0),
                message=self._get_status_message(task.status),
                created_at=task.created_at,
                estimated_completion=task.completed_at
            )
        
        @self.app.get("/download/{task_id}")
        async def download_summary(task_id: str):
            """Download summary results."""
            if task_id not in self.tasks:
                raise HTTPException(status_code=404, detail="Task not found")
            
            task = self.tasks[task_id]
            
            if task.status != TaskStatus.COMPLETED:
                raise HTTPException(status_code=400, detail="Task not completed")
            
            return JSONResponse(content={
                "task_id": task_id,
                "title": task.title,
                "summary": task.summary,
                "key_points": task.key_points,
                "transcript": task.transcript,
                "duration": task.duration,
                "created_at": task.created_at.isoformat(),
                "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            })
        
        @self.app.get("/health", response_model=HealthResponse)
        async def health_check():
            """Health check endpoint."""
            services = {
                "youtube_downloader": True,
                "transcription": True,
                "summarizer": await self.summarizer_service.check_ollama_health(),
            }
            
            return HealthResponse(
                status="healthy" if all(services.values()) else "degraded",
                timestamp=datetime.now(),
                services=services
            )
        
        @self.app.get("/")
        async def root():
            """Root endpoint with API information."""
            return {
                "message": "YouTube Video Summarizer API",
                "version": "1.0.0",
                "docs": "/docs",
                "health": "/health",
                "endpoints": {
                    "POST /summarize": "Create a new summarization task",
                    "GET /status/{task_id}": "Get task status",
                    "GET /download/{task_id}": "Download summary results",
                    "GET /health": "Health check",
                }
            }
    
    async def _process_summary_task(self, task_id: str, request: SummaryRequest):
        """Process summarization task in background."""
        task = self.tasks[task_id]
        
        try:
            # Step 1: Download video
            task.status = TaskStatus.DOWNLOADING
            audio_file, metadata = await self.youtube_downloader.download_video(
                str(request.url), task_id
            )
            
            # Update task with metadata
            task.title = metadata.get('title')
            task.duration = metadata.get('duration')
            
            # Step 2: Transcribe audio
            task.status = TaskStatus.TRANSCRIBING
            transcription_result = await self.transcription_service.transcribe_audio(audio_file)
            
            task.transcript = transcription_result['transcription']
            
            # Step 3: Summarize
            task.status = TaskStatus.SUMMARIZING
            
            # Chunk transcription if too long
            chunks = self.transcription_service.chunk_transcription(
                transcription_result['transcription']
            )
            
            # Generate summary
            summary = await self.summarizer_service.summarize_chunks(
                chunks, request.summary_type, request.max_length
            )
            task.summary = summary
            
            # Extract key points
            key_points = await self.summarizer_service.extract_key_points(
                transcription_result['transcription']
            )
            task.key_points = key_points
            
            # Mark as completed
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            
            # Cleanup
            self.youtube_downloader.cleanup_audio_file(task_id)
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = str(e)
            task.completed_at = datetime.now()
            
            # Cleanup on failure
            self.youtube_downloader.cleanup_audio_file(task_id)
    
    def _get_status_message(self, status: TaskStatus) -> str:
        """Get human-readable status message."""
        messages = {
            TaskStatus.PENDING: "Task is queued for processing",
            TaskStatus.DOWNLOADING: "Downloading YouTube video",
            TaskStatus.TRANSCRIBING: "Converting speech to text",
            TaskStatus.SUMMARIZING: "Generating summary with AI",
            TaskStatus.COMPLETED: "Summary completed successfully",
            TaskStatus.FAILED: "Task failed - check error details",
        }
        return messages.get(status, "Unknown status")


# Create application instance
app = YouTubeSummarizer().app


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    ) 