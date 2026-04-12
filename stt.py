# stt.py — Converts audio to text using Groq's Whisper API

import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

def transcribe_audio(audio_file_path: str) -> dict:
    """
    Takes an audio file path, sends it to Groq Whisper,
    and returns the transcribed text.
    """
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    
    try:
        with open(audio_file_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                file=(os.path.basename(audio_file_path), audio_file.read()),
                model="whisper-large-v3",
                response_format="verbose_json",
            )
        
        return {
            "success": True,
            "text": transcription.text,
            "language": getattr(transcription, 'language', 'unknown')
        }
    
    except Exception as e:
        return {
            "success": False,
            "text": "",
            "error": str(e)
        }