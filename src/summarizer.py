import asyncio
import json
from typing import Dict, List, Optional
import httpx
from config.settings import settings


class SummarizerService:
    """Handles text summarization using Ollama or OpenAI."""
    
    def __init__(self):
        self.ollama_base_url = settings.ollama_base_url
        self.ollama_model = settings.ollama_model
        self.openai_api_key = settings.openai_api_key
        self.openai_model = settings.openai_model
    
    async def summarize_text(self, text: str, summary_type: str = "comprehensive", 
                           max_length: int = 500) -> str:
        """
        Summarize text using LLM.
        
        Args:
            text: Text to summarize
            summary_type: Type of summary (comprehensive, bullet_points, key_points)
            max_length: Maximum length of summary
            
        Returns:
            Generated summary
        """
        if self.openai_api_key:
            return await self._summarize_with_openai(text, summary_type, max_length)
        else:
            return await self._summarize_with_ollama(text, summary_type, max_length)
    
    async def _summarize_with_ollama(self, text: str, summary_type: str, 
                                   max_length: int) -> str:
        """Summarize using Ollama."""
        prompt = self._create_summary_prompt(text, summary_type, max_length)
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                response = await client.post(
                    f"{self.ollama_base_url}/api/generate",
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "top_p": 0.9,
                            "max_tokens": max_length * 2,
                        }
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get('response', '').strip()
                else:
                    raise Exception(f"Ollama API error: {response.status_code}")
                    
            except Exception as e:
                raise Exception(f"Failed to summarize with Ollama: {str(e)}")
    
    async def _summarize_with_openai(self, text: str, summary_type: str, 
                                   max_length: int) -> str:
        """Summarize using OpenAI."""
        prompt = self._create_summary_prompt(text, summary_type, max_length)
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.openai_api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.openai_model,
                        "messages": [
                            {"role": "system", "content": "You are a helpful assistant that creates concise and accurate summaries."},
                            {"role": "user", "content": prompt}
                        ],
                        "max_tokens": max_length * 2,
                        "temperature": 0.7,
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result['choices'][0]['message']['content'].strip()
                else:
                    raise Exception(f"OpenAI API error: {response.status_code}")
                    
            except Exception as e:
                raise Exception(f"Failed to summarize with OpenAI: {str(e)}")
    
    def _create_summary_prompt(self, text: str, summary_type: str, 
                             max_length: int) -> str:
        """Create appropriate prompt based on summary type."""
        base_prompt = f"""
Please create a {summary_type} summary of the following text. 
The summary should be no more than {max_length} words and capture the main points clearly.

Text to summarize:
{text}

Summary:
"""
        
        if summary_type == "bullet_points":
            base_prompt += "\nPlease format the summary as bullet points."
        elif summary_type == "key_points":
            base_prompt += "\nPlease extract the key points and main ideas."
        
        return base_prompt
    
    async def summarize_chunks(self, chunks: List[str], summary_type: str = "comprehensive",
                             max_length: int = 500) -> str:
        """
        Summarize multiple text chunks and combine them.
        
        Args:
            chunks: List of text chunks
            summary_type: Type of summary
            max_length: Maximum length of final summary
            
        Returns:
            Combined summary
        """
        if not chunks:
            return ""
        
        if len(chunks) == 1:
            return await self.summarize_text(chunks[0], summary_type, max_length)
        
        # Summarize each chunk
        chunk_summaries = []
        for chunk in chunks:
            summary = await self.summarize_text(chunk, "key_points", max_length // len(chunks))
            chunk_summaries.append(summary)
        
        # Combine chunk summaries
        combined_text = "\n\n".join(chunk_summaries)
        
        # Create final summary
        final_summary = await self.summarize_text(combined_text, summary_type, max_length)
        
        return final_summary
    
    async def extract_key_points(self, text: str, num_points: int = 10) -> List[str]:
        """
        Extract key points from text.
        
        Args:
            text: Text to analyze
            num_points: Number of key points to extract
            
        Returns:
            List of key points
        """
        prompt = f"""
Extract {num_points} key points from the following text. 
Each point should be a concise sentence that captures an important idea.

Text:
{text}

Key Points:
"""
        
        try:
            if self.openai_api_key:
                summary = await self._summarize_with_openai(text, "key_points", 1000)
            else:
                summary = await self._summarize_with_ollama(text, "key_points", 1000)
            
            # Parse key points from response
            points = [point.strip() for point in summary.split('\n') if point.strip()]
            return points[:num_points]
            
        except Exception as e:
            # Fallback: simple sentence extraction
            sentences = text.split('. ')
            return [s.strip() for s in sentences[:num_points] if s.strip()]
    
    async def check_ollama_health(self) -> bool:
        """Check if Ollama service is running."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.ollama_base_url}/api/tags")
                return response.status_code == 200
        except:
            return False 