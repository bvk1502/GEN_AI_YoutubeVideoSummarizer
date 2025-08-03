import os
from pathlib import Path
from typing import Optional
from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    """Application settings."""
    
    # YouTube Settings
    youtube_download_path: str = Field(default="./downloads", env="YOUTUBE_DOWNLOAD_PATH")
    youtube_max_duration: int = Field(default=3600, env="YOUTUBE_MAX_DURATION")
    
    # Whisper Settings
    whisper_model: str = Field(default="base", env="WHISPER_MODEL")
    whisper_language: str = Field(default="auto", env="WHISPER_LANGUAGE")
    
    # Ollama Settings
    ollama_base_url: str = Field(default="http://localhost:11434", env="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama2", env="OLLAMA_MODEL")
    
    # OpenAI Settings (Alternative)
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-3.5-turbo", env="OPENAI_MODEL")
    
    # Server Settings
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")
    debug: bool = Field(default=True, env="DEBUG")
    
    # Storage Settings
    temp_dir: str = Field(default="./temp", env="TEMP_DIR")
    max_file_size: str = Field(default="500MB", env="MAX_FILE_SIZE")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    def __post_init__(self):
        """Create necessary directories."""
        Path(self.youtube_download_path).mkdir(parents=True, exist_ok=True)
        Path(self.temp_dir).mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings() 