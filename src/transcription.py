import asyncio
import tempfile
from pathlib import Path
from typing import Dict, Optional
import whisper
from config.settings import settings


class TranscriptionService:
    """Handles audio transcription using OpenAI Whisper."""
    
    def __init__(self):
        self.model = None
        self.model_name = settings.whisper_model
        self.language = settings.whisper_language
    
    async def load_model(self):
        """Load Whisper model asynchronously."""
        if self.model is None:
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                None, whisper.load_model, self.model_name
            )
    
    async def transcribe_audio(self, audio_file_path: str) -> Dict:
        """
        Transcribe audio file to text.
        
        Args:
            audio_file_path: Path to audio file
            
        Returns:
            Dictionary containing transcription results
        """
        await self.load_model()
        
        loop = asyncio.get_event_loop()
        
        try:
            # Transcribe audio
            result = await loop.run_in_executor(
                None, self.model.transcribe, audio_file_path
            )
            
            # Extract transcription and segments
            transcription = result.get('text', '').strip()
            segments = result.get('segments', [])
            
            # Process segments for better formatting
            processed_segments = []
            for segment in segments:
                processed_segments.append({
                    'start': segment.get('start', 0),
                    'end': segment.get('end', 0),
                    'text': segment.get('text', '').strip(),
                })
            
            return {
                'transcription': transcription,
                'segments': processed_segments,
                'language': result.get('language', 'unknown'),
                'duration': result.get('duration', 0),
            }
            
        except Exception as e:
            raise Exception(f"Transcription failed: {str(e)}")
    
    def chunk_transcription(self, transcription: str, max_chunk_size: int = 4000) -> list:
        """
        Split transcription into chunks for LLM processing.
        
        Args:
            transcription: Full transcription text
            max_chunk_size: Maximum characters per chunk
            
        Returns:
            List of text chunks
        """
        if len(transcription) <= max_chunk_size:
            return [transcription]
        
        chunks = []
        sentences = transcription.split('. ')
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) + 2 <= max_chunk_size:
                current_chunk += sentence + ". "
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence + ". "
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def extract_key_points(self, segments: list, num_points: int = 10) -> list:
        """
        Extract key points from transcription segments.
        
        Args:
            segments: List of transcription segments
            num_points: Number of key points to extract
            
        Returns:
            List of key points
        """
        # Simple extraction based on segment length and position
        # In a more sophisticated implementation, you could use NLP techniques
        
        if not segments:
            return []
        
        # Sort segments by length (longer segments might contain more important info)
        sorted_segments = sorted(segments, key=lambda x: len(x['text']), reverse=True)
        
        # Take the longest segments as key points
        key_points = []
        for segment in sorted_segments[:num_points]:
            key_points.append({
                'time': f"{int(segment['start']//60)}:{int(segment['start']%60):02d}",
                'text': segment['text'][:200] + "..." if len(segment['text']) > 200 else segment['text']
            })
        
        return key_points 