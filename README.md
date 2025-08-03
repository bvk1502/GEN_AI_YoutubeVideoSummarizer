# YouTube Video Summarizer

A powerful YouTube video summarizer that uses open-source LLMs to generate comprehensive summaries of video content.

## Features

- 🎥 **YouTube Video Download**: Download videos using yt-dlp
- 🎤 **Speech-to-Text**: Transcribe audio using OpenAI Whisper
- 🤖 **AI Summarization**: Generate summaries using Ollama (open-source LLMs)
- 🌐 **Web Interface**: FastAPI backend with Streamlit frontend
- 📱 **Responsive Design**: Modern, user-friendly interface
- ⚡ **Fast Processing**: Optimized for quick results

## Prerequisites

1. **Python 3.9+**
2. **uv** (Python package manager)
3. **Ollama** (for local LLM inference)
4. **FFmpeg** (for audio processing)

## Installation

### 1. Install uv
```bash
pip install uv
```

### 2. Install Ollama
Visit [ollama.ai](https://ollama.ai) and follow the installation instructions.

### 3. Install FFmpeg
- **Windows**: Download from [ffmpeg.org](https://ffmpeg.org/download.html)
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt install ffmpeg`

### 4. Clone and Setup
```bash
git clone <your-repo-url>
cd youtube-summarizer
uv sync
```

### 5. Environment Setup
```bash
cp .env.example .env
# Edit .env with your preferences
```

### 6. Download Ollama Model
```bash
ollama pull llama2
# or
ollama pull mistral
```

## Usage

### Option 1: Streamlit UI (Recommended)
```bash
uv run streamlit run ui/streamlit_app.py
```

### Option 2: FastAPI Backend
```bash
uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### Option 3: Command Line
```bash
uv run python src/main.py --url "https://www.youtube.com/watch?v=VIDEO_ID"
```

## API Endpoints

- `POST /summarize`: Submit a YouTube URL for summarization
- `GET /status/{task_id}`: Check processing status
- `GET /download/{task_id}`: Download summary results
- `GET /health`: Health check endpoint

## Configuration

Edit `.env` file to customize:

- **YouTube Settings**: Download path, max duration
- **Whisper Settings**: Model size, language
- **Ollama Settings**: Model type, server URL
- **Server Settings**: Host, port, debug mode

## Supported Models

### Whisper Models
- `tiny`: Fastest, least accurate
- `base`: Good balance of speed/accuracy
- `small`: Better accuracy, slower
- `medium`: High accuracy, slower
- `large`: Best accuracy, slowest

### Ollama Models
- `llama2`: General purpose
- `mistral`: Fast and efficient
- `codellama`: Code-focused
- `llama2-uncensored`: Uncensored responses

## Architecture 