# 🎙️ Voice-Controlled AI Agent

A voice-powered AI agent that transcribes speech, detects intent, carries out the action and speaks its reply.

## Architecture

```mermaid
flowchart TD
    A[Browser mic or audio upload] --> B[Speech to text<br/>Whisper on Groq]
    T[Typed command] --> C
    B --> C[Intent detection<br/>GPT-OSS 120B on Groq]
    C -->|create file / write code| D{User confirms?}
    D -->|Yes| E[Run tool<br/>writes to output/ only]
    D -->|Cancel| X[Nothing is changed]
    C -->|summarize / chat| E
    E --> F[Reply on screen + session memory]
    F --> G[Spoken reply<br/>Orpheus on Groq]
```

| File | What it does |
|---|---|
| `app.py` | Streamlit interface and pipeline |
| `recorder.py` | Saves mic or uploaded audio to a temporary file |
| `stt.py` | Speech to text |
| `intent_agent.py` | Intent detection, chat, code and summaries |
| `tools.py` | Creates and writes files |
| `tts.py` | Text to speech |
| `config.py` | Model settings |

## Features
- Browser microphone recording and audio file upload
- Speech-to-text via the Groq Whisper API
- Intent classification (create file, write code, summarize, chat)
- Spoken replies with a choice of six English voices
- Files are written only to the `output/` folder and never overwrite existing ones
- Human-in-the-loop confirmation for file operations
- Session memory and history

## Setup

1. Clone the repo
2. Create a `.env` file with `GROQ_API_KEY=key`
3. Install: `pip install -r requirements.txt`
4. Run: `streamlit run app.py`

If replies aren't spoken, the app shows the reason under the reply. Groq may ask you to accept the voice model's terms once in its console.

To use a different model, set `LLM_MODEL`, `STT_MODEL` or `TTS_MODEL` in `.env`.

## Limitations
- Spoken replies are English only and read about the first 600 characters
- Memory lasts for the current browser session

## Why Groq
Groq's API is used instead of a local Whisper model because it is easy to set up and needs no GPU.
