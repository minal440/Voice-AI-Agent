# 🎙️ Voice-Controlled Local AI Agent

A voice-powered AI agent that transcribes speech, detects intent, and executes local actions.

## Architecture
## Features
-  Microphone recording & audio file upload
-  Speech-to-text via Groq Whisper API
-  Intent classification (create file, write code, summarize, chat)
-  Tool execution with safety constraints (output/ folder only)
-  Human-in-the-loop confirmation for file operations
-  Session memory and history

## Setup

1. Clone the repo
2. Create `.env` file with `GROQ_API_KEY=key`
3. Install: `pip install -r requirements.txt`
4. Run: `streamlit run app.py`

## Hardware Notes
Using Groq API instead of local Whisper due to ease of setup and free availability.