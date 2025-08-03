import asyncio
import json
import time
from datetime import datetime
from typing import Optional
import streamlit as st
import httpx
import requests
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="YouTube Video Summarizer",
    page_icon="��",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    .status-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .status-pending { background-color: #fff3cd; border: 1px solid #ffeaa7; }
    .status-processing { background-color: #d1ecf1; border: 1px solid #bee5eb; }
    .status-completed { background-color: #d4edda; border: 1px solid #c3e6cb; }
    .status-failed { background-color: #f8d7da; border: 1px solid #f5c6cb; }
    .summary-box {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
        margin: 1rem 0;
    }
    .key-points {
        background-color: #e3f2fd;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Configuration
API_BASE_URL = "http://localhost:8000"


class YouTubeSummarizerUI:
    """Streamlit UI for YouTube Video Summarizer."""
    
    def __init__(self):
        self.api_base_url = API_BASE_URL
    
    def main(self):
        """Main application interface."""
        # Header
        st.markdown('<h1 class="main-header">🎥 YouTube Video Summarizer</h1>', unsafe_allow_html=True)
        
        # Sidebar
        self._setup_sidebar()
        
        # Main content
        tab1, tab2, tab3 = st.tabs(["📝 New Summary", "📊 Task Status", "ℹ️ About"])
        
        with tab1:
            self._new_summary_tab()
        
        with tab2:
            self._task_status_tab()
        
        with tab3:
            self._about_tab()
    
    def _setup_sidebar(self):
        """Setup sidebar with configuration options."""
        st.sidebar.title("⚙️ Configuration")
        
        st.sidebar.subheader("Summary Settings")
        summary_type = st.sidebar.selectbox(
            "Summary Type",
            ["comprehensive", "bullet_points", "key_points"],
            help="Choose the format of your summary"
        )
        
        max_length = st.sidebar.slider(
            "Max Summary Length",
            min_value=100,
            max_value=1000,
            value=500,
            step=50,
            help="Maximum number of words in the summary"
        )
        
        language = st.sidebar.text_input(
            "Language (optional)",
            value="",
            help="Specify language for transcription (leave empty for auto-detect)"
        )
        
        # Store in session state
        st.session_state.summary_type = summary_type
        st.session_state.max_length = max_length
        st.session_state.language = language if language else None
        
        # Health check
        st.sidebar.subheader("🔍 System Status")
        if self._check_health():
            st.sidebar.success("✅ API Connected")
        else:
            st.sidebar.error("❌ API Unavailable")
    
    def _new_summary_tab(self):
        """New summary creation tab."""
        st.header("Create New Summary")
        
        # URL input
        url = st.text_input(
            "YouTube Video URL",
            placeholder="https://www.youtube.com/watch?v=...",
            help="Paste a YouTube video URL to summarize"
        )
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            if st.button("🚀 Start Summarization", type="primary", use_container_width=True):
                if url:
                    self._start_summarization(url)
                else:
                    st.error("Please enter a YouTube URL")
        
        with col2:
            if st.button("🔍 Preview Video", use_container_width=True):
                if url:
                    self._preview_video(url)
                else:
                    st.error("Please enter a YouTube URL")
        
        # Display current task if exists
        if 'current_task_id' in st.session_state:
            self._display_current_task() 