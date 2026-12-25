# recorder.py — Saves recorded or uploaded audio to a temporary file

import os
import tempfile


def save_uploaded_audio(uploaded_file) -> str:
    """
    Saves audio from the browser mic or file uploader to disk and returns the path.
    """
    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=os.path.splitext(uploaded_file.name)[1] or '.wav',
        prefix='voice_agent_'
    ) as temp_file:
        temp_file.write(uploaded_file.getvalue())
    return temp_file.name
