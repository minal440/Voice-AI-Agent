# config.py — Model settings in one place, so swapping a model is a one-line change

import os
from dotenv import load_dotenv

load_dotenv()

LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")
STT_MODEL = os.environ.get("STT_MODEL", "whisper-large-v3")
TTS_MODEL = os.environ.get("TTS_MODEL", "canopylabs/orpheus-v1-english")

# How much of a reply is read aloud. Each 200 characters is one Groq request.
TTS_MAX_CHARS = 600

# gpt-oss models "think" before answering, and that thinking counts towards
# max_tokens. Low effort keeps replies fast. Other models may reject this option.
LLM_OPTIONS = {"reasoning_effort": "low"} if "gpt-oss" in LLM_MODEL else {}
