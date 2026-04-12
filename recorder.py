# recorder.py — Records audio from the microphone

import sounddevice as sd
import soundfile as sf
import numpy as np
import tempfile
import os

SAMPLE_RATE = 16000  # 16kHz is what Whisper expects
CHANNELS = 1         # Mono audio


def record_audio(duration: int = 5) -> str:
    """
    Records audio from the microphone for `duration` seconds.
    Returns the path to the saved .wav file.
    """
    print(f"Recording for {duration} seconds...")
    
    # Record the audio
    audio_data = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype=np.float32
    )
    sd.wait()  # Wait until recording is done
    
    # Save to a temporary .wav file
    temp_file = tempfile.NamedTemporaryFile(
        delete=False, 
        suffix='.wav',
        prefix='voice_recording_'
    )
    sf.write(temp_file.name, audio_data, SAMPLE_RATE)
    
    return temp_file.name


def save_uploaded_audio(uploaded_file) -> str:
    """
    Saves a Streamlit uploaded file to disk and returns the path.
    """
    temp_file = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=os.path.splitext(uploaded_file.name)[1],
        prefix='uploaded_audio_'
    )
    temp_file.write(uploaded_file.read())
    temp_file.close()
    return temp_file.name