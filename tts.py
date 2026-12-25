# tts.py — Turns the agent's reply into speech using Groq's Orpheus voices

import io
import os
import re
import wave
from groq import Groq
from config import TTS_MODEL, TTS_MAX_CHARS

VOICES = ["hannah", "autumn", "diana", "austin", "daniel", "troy"]
CHUNK_LIMIT = 200  # Groq accepts at most 200 characters per request


def clean_for_speech(text: str) -> str:
    """Removes code, markdown and emoji, which sound wrong when read aloud."""
    text = re.sub(r'```.*?(```|$)', ' ', text, flags=re.DOTALL)  # Code blocks
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)         # Links: keep the label
    text = re.sub(r'^\s*(#+|[-*+]|\d+\.)\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'[*`|\[\]<>#]', ' ', text)
    text = re.sub(r'[\U0001F000-\U0001FAFF\u2190-\u2BFF\uFE0F]', '', text)
    # Give each line an ending, so headings and bullets don't run together
    lines = [line.strip() for line in text.splitlines() if re.search(r'\w', line)]
    lines = [line if line[-1] in '.!?:;,' else line + '.' for line in lines]
    return re.sub(r'\s+', ' ', ' '.join(lines)).strip()


def split_text(text: str) -> list:
    """Splits text into chunks of up to 200 characters, at sentence ends where possible."""
    chunks, current = [], ""
    for sentence in re.split(r'(?<=[.!?])\s+', text):
        # A sentence that is too long on its own is split between words
        pieces = [sentence]
        if len(sentence) > CHUNK_LIMIT:
            pieces = [p.strip() for p in re.findall(r'.{1,%d}(?:\s|$)|\S{%d}' % (CHUNK_LIMIT, CHUNK_LIMIT), sentence)]
        for piece in pieces:
            if current and len(current) + 1 + len(piece) > CHUNK_LIMIT:
                chunks.append(current)
                current = piece
            else:
                current = f"{current} {piece}".strip()
    if current:
        chunks.append(current)
    return chunks


def join_wavs(parts: list) -> bytes:
    """Joins several WAV clips into one."""
    output = io.BytesIO()
    with wave.open(output, 'wb') as out:
        for i, part in enumerate(parts):
            with wave.open(io.BytesIO(part), 'rb') as clip:
                if i == 0:
                    out.setnchannels(clip.getnchannels())
                    out.setsampwidth(clip.getsampwidth())
                    out.setframerate(clip.getframerate())
                out.writeframes(clip.readframes(clip.getnframes()))
    return output.getvalue()


def synthesize_speech(text: str, voice: str = VOICES[0]) -> dict:
    """
    Converts text to speech and returns WAV audio.
    Long replies are cut to about TTS_MAX_CHARS, to stay fast and within rate limits.
    """
    text = clean_for_speech(text)
    if not text:
        return {"success": False, "error": "There was nothing to read aloud."}
    
    letters = [c for c in text if c.isalpha()]
    if sum(c.isascii() for c in letters) < len(letters) * 0.7:
        return {"success": False, "error": "Spoken replies only work in English for now."}
    
    chunks = split_text(text)
    keep = max(1, TTS_MAX_CHARS // CHUNK_LIMIT)
    
    try:
        client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        parts = []
        for chunk in chunks[:keep]:
            response = client.audio.speech.create(
                model=TTS_MODEL,
                voice=voice,
                input=chunk,
                response_format="wav",
            )
            parts.append(response.read())
        return {"success": True, "audio": join_wavs(parts), "shortened": len(chunks) > keep}
    
    except Exception as e:
        error = str(e)
        if "terms" in error.lower():
            error = (f"Groq needs you to accept the voice model's terms once. Open "
                     f"https://console.groq.com/playground?model={TTS_MODEL} and accept them.")
        return {"success": False, "error": error}
