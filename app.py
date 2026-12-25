# app.py — Main Streamlit UI for the Voice AI Agent

import streamlit as st
import html
import os
import time
from pathlib import Path
from dotenv import load_dotenv

from stt import transcribe_audio
from intent_agent import classify_intent
from tools import execute_tool, unique_path
from recorder import save_uploaded_audio
from tts import VOICES, synthesize_speech

load_dotenv()

# ─── Page Configuration ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="Voice AI Agent",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS Styling ───────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
    }
    
    /* Cards */
    .result-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 20px;
        margin: 10px 0;
        backdrop-filter: blur(10px);
    }
    
    .step-label {
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 2px;
        text-transform: uppercase;
        color: #6c63ff;
        margin-bottom: 8px;
    }
    
    .step-content {
        font-size: 16px;
        color: #e0e0e0;
        line-height: 1.6;
    }
    
    /* Intent badge */
    .intent-badge {
        display: inline-block;
        padding: 6px 16px;
        border-radius: 20px;
        font-weight: 700;
        font-size: 14px;
        letter-spacing: 1px;
        text-transform: uppercase;
    }
    
    .intent-write_code { background: #1a3a5c; color: #4fc3f7; border: 1px solid #4fc3f7; }
    .intent-create_file { background: #1a3a1a; color: #81c784; border: 1px solid #81c784; }
    .intent-summarize { background: #3a1a5c; color: #ce93d8; border: 1px solid #ce93d8; }
    .intent-general_chat { background: #3a2a1a; color: #ffb74d; border: 1px solid #ffb74d; }
    
    /* History item */
    .history-item {
        border-left: 3px solid #6c63ff;
        padding: 8px 12px;
        margin: 8px 0;
        background: rgba(108, 99, 255, 0.05);
        border-radius: 0 8px 8px 0;
        font-size: 13px;
        color: #ccc;
    }
    
    .header-title {
        font-size: 42px;
        font-weight: 800;
        background: linear-gradient(135deg, #6c63ff, #3ecfcf);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
    }
    
    .header-sub {
        text-align: center;
        color: #888;
        font-size: 16px;
        margin-top: -10px;
    }
</style>
""", unsafe_allow_html=True)


# ─── Session State Initialization ─────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []  # List of all past interactions

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # For LLM memory

if "pending_confirmation" not in st.session_state:
    st.session_state.pending_confirmation = None  # For human-in-the-loop

if "last_result" not in st.session_state:
    st.session_state.last_result = None  # Latest result, kept so it survives reruns


# ─── Pipeline Helpers ─────────────────────────────────────────────────────────
# Streamlit reruns this whole script on every click, so anything that must still be
# there after a click (a pending action, a result) is kept in st.session_state.
FILE_INTENTS = ["create_file", "write_code"]


def queue_recording():
    """Runs when the user stops recording: sends the audio to the pipeline."""
    if st.session_state.mic:
        st.session_state["process_audio"] = save_uploaded_audio(st.session_state.mic)


def run_action(request: dict):
    """Executes the tool, then saves the result and updates history."""
    intent_data = request["intent_data"]
    intent = intent_data.get("intent", "general_chat")
    transcription = request["transcription"]
    
    result = execute_tool(intent_data, transcription, st.session_state.chat_history)
    
    st.session_state.last_result = {**request, "result": result}
    st.session_state.history.append({
        "transcription": transcription,
        "intent": intent,
        "action": result.get("action", ""),
        "output": result.get("output", ""),
        "filename": result.get("filename"),
        "timestamp": time.strftime("%H:%M:%S")
    })
    
    # Update chat history for memory
    if intent == "general_chat" and result["success"]:
        st.session_state.chat_history.append({"role": "user", "content": transcription})
        st.session_state.chat_history.append({"role": "assistant", "content": result.get("output", "")})


def show_request(request: dict):
    """Shows Step 1 (transcription) and Step 2 (intent)."""
    st.markdown('<div class="step-label">Step 1 — Speech to Text</div>', unsafe_allow_html=True)
    icon = "💬" if request["from_audio"] else "⌨️"
    st.markdown(f'<div class="step-content">{icon} "{html.escape(request["transcription"])}"</div>', unsafe_allow_html=True)
    if request["from_audio"]:
        st.caption(f"Detected language: {request['language']}")
    else:
        st.caption("(Text input — no transcription needed)")
    
    intent_data = request["intent_data"]
    intent = html.escape(str(intent_data.get("intent", "general_chat")))
    confidence = str(intent_data.get("confidence") or "medium")
    description = html.escape(str(intent_data.get("description") or ""))
    
    st.markdown('<div class="step-label">Step 2 — Intent Detection</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="intent-badge intent-{intent}">{intent.replace("_", " ").title()}</div>',
        unsafe_allow_html=True
    )
    st.markdown(f'<div class="step-content" style="margin-top:10px">{description}</div>', unsafe_allow_html=True)
    with st.expander("🔍 Full Intent Analysis"):
        st.json(intent_data)
    confidence_colors = {"high": "🟢", "medium": "🟡", "low": "🔴"}
    st.caption(f"Confidence: {confidence_colors.get(confidence, '⚪')} {confidence.title()}")


def show_result(last: dict):
    """Shows Step 3 (action taken) and Step 4 (output)."""
    result = last["result"]
    intent = last["intent_data"].get("intent")
    
    st.markdown('<div class="step-label">Step 3 — Tool Execution</div>', unsafe_allow_html=True)
    if not result["success"]:
        st.error(result.get("output", "❌ Execution failed"))
        return
    st.markdown(f"⚡ Action: **{result.get('action', 'Unknown Action')}**")
    if result.get("filename"):
        st.markdown(f"📁 File: `output/{result['filename']}`")
    
    st.markdown('<div class="step-label">Step 4 — Output</div>', unsafe_allow_html=True)
    st.markdown(result.get("output", "No output"))
    
    file_content = result.get("file_content")
    if file_content and intent == "write_code":
        st.markdown("**Generated Code:**")
        st.code(file_content, language=(last["intent_data"].get("language") or "python").lower())
    elif file_content and intent == "summarize":
        st.markdown("**Summary saved to file** ✅")


def speak_result(last: dict, voice: str):
    """Reads the reply aloud. The audio is made once per reply and voice, then reused."""
    if not last["result"]["success"]:
        return
    if last.get("speech_voice") != voice:
        with st.spinner("🔊 Preparing voice..."):
            last["speech"] = synthesize_speech(last["result"].get("output", ""), voice)
        last["speech_voice"] = voice
    
    speech = last["speech"]
    if speech["success"]:
        st.audio(speech["audio"], format="audio/wav", autoplay=True)
        if speech["shortened"]:
            st.caption("🔊 Reading the first part only. The full reply is above.")
    else:
        st.caption(f"🔇 No voice for this reply: {speech['error']}")


# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown('<div class="header-title">🎙️ Voice AI Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="header-sub">Speak. It listens. It acts.</div>', unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    
    # Spoken replies
    speak_replies = st.toggle(
        "Speak replies aloud",
        value=True,
        help="Reads the start of each reply aloud. English only."
    )
    voice = st.selectbox("Voice", VOICES, format_func=str.title, disabled=not speak_replies)
    
    # Confirmation toggle (Human-in-the-Loop bonus feature)
    require_confirmation = st.toggle(
        "Ask before file operations", 
        value=True,
        help="When ON, the system asks you to confirm before creating/writing files"
    )
    
    st.divider()
    
    # Output folder viewer
    st.markdown("## 📁 Output Files")
    output_path = Path("output")
    output_files = list(output_path.glob("*")) if output_path.exists() else []
    
    if output_files:
        for f in sorted(output_files, key=os.path.getmtime, reverse=True):
            if f.is_file():
                file_size = f.stat().st_size
                st.markdown(f"📄 **{f.name}** `{file_size}B`")
    else:
        st.caption("No files created yet")
    
    st.divider()
    
    # Session history
    st.markdown("## 🕒 Session History")
    if st.session_state.history:
        for i, item in enumerate(reversed(st.session_state.history[-5:])):
            st.markdown(
                f'<div class="history-item">#{len(st.session_state.history)-i} '
                f'<b>{item["intent"].replace("_", " ").title()}</b><br>'
                f'{html.escape(item["transcription"][:50])}...</div>',
                unsafe_allow_html=True
            )
        if st.button("🗑️ Clear History"):
            st.session_state.history = []
            st.session_state.chat_history = []
            st.session_state.last_result = None
            st.rerun()
    else:
        st.caption("No interactions yet")


# ─── Main Content Area ─────────────────────────────────────────────────────────

# Two columns: Input on left, Results on right
col_input, col_results = st.columns([1, 1.2], gap="large")

with col_input:
    st.markdown("### 🎤 Input")
    
    # Tabs for microphone vs file upload
    tab_mic, tab_upload, tab_text = st.tabs(["🎙️ Microphone", "📂 Upload Audio", "⌨️ Type Text"])
    
    # --- Microphone Tab ---
    with tab_mic:
        st.markdown("Click the mic, speak, then click again to stop. It runs automatically.")
        st.audio_input(
            "Record a command",
            key="mic",
            on_change=queue_recording,
            label_visibility="collapsed"
        )
    
    # --- File Upload Tab ---
    with tab_upload:
        st.markdown("Upload a `.wav` or `.mp3` audio file.")
        uploaded_file = st.file_uploader(
            "Choose audio file", 
            type=["wav", "mp3", "m4a", "ogg"],
            label_visibility="collapsed"
        )
        
        if uploaded_file:
            st.audio(uploaded_file)
            if st.button("🚀 Process Upload", width="stretch", type="primary"):
                saved_path = save_uploaded_audio(uploaded_file)
                st.session_state["process_audio"] = saved_path
    
    # --- Text Input Tab ---
    with tab_text:
        st.markdown("Type your command directly (for testing).")
        text_input = st.text_area(
            "Your command:", 
            placeholder="e.g. Create a Python file with a fibonacci function",
            height=100,
            label_visibility="collapsed"
        )
        if st.button("🚀 Process Text", width="stretch", type="primary"):
            if text_input.strip():
                st.session_state["process_text"] = text_input.strip()
            else:
                st.warning("Please type something first!")


# ─── Processing Pipeline ───────────────────────────────────────────────────────
with col_results:
    st.markdown("### 📊 Pipeline Results")
    
    # Check if we need to process audio or text
    process_audio = st.session_state.pop("process_audio", None)
    process_text = st.session_state.pop("process_text", None)
    
    if process_audio or process_text:
        # A new request replaces whatever was on screen before
        st.session_state.pending_confirmation = None
        st.session_state.last_result = None
        
        transcription = process_text
        language = None
        error = None
        
        if process_audio:
            with st.spinner("🔄 Transcribing audio..."):
                stt_result = transcribe_audio(process_audio)
            os.remove(process_audio)  # The recording is no longer needed
            if not stt_result["success"]:
                error = f"❌ Transcription failed: {stt_result.get('error')}"
            elif not stt_result["text"].strip():
                error = "❌ No speech detected. Please try again."
            else:
                transcription = stt_result["text"].strip()
                language = stt_result.get("language")
        
        if not error:
            with st.spinner("🧠 Analyzing intent..."):
                intent_data = classify_intent(transcription)
            if not intent_data.get("success"):
                error = f"❌ Intent classification failed: {intent_data.get('error')}"
        
        if error:
            st.error(error)
        else:
            request = {
                "transcription": transcription,
                "from_audio": bool(process_audio),
                "language": language,
                "intent_data": intent_data
            }
            if require_confirmation and intent_data.get("intent") in FILE_INTENTS:
                # Remember the request until the user clicks Yes or Cancel
                st.session_state.pending_confirmation = request
            else:
                with st.spinner("⚙️ Executing action..."):
                    run_action(request)
            # Rerun to draw the saved state and refresh the sidebar file list
            st.rerun()
    
    elif st.session_state.pending_confirmation:
        # ── Human-in-the-Loop Confirmation ────────────────────
        request = st.session_state.pending_confirmation
        show_request(request)
        
        intent = request["intent_data"]["intent"]
        filename = request["intent_data"].get("filename")
        target = f"`output/{unique_path(filename).name}`" if filename else "a new file"
        
        st.markdown('<div class="step-label">Step 2.5 — Confirmation Required</div>', unsafe_allow_html=True)
        st.markdown(f"🔒 This will **{intent.replace('_', ' ')}**: {target}  \nDo you want to proceed?")
        
        col_yes, col_no = st.columns(2)
        with col_yes:
            confirmed = st.button("✅ Yes, proceed", width="stretch", type="primary")
        with col_no:
            cancelled = st.button("❌ Cancel", width="stretch")
        
        if confirmed:
            with st.spinner("⚙️ Executing action..."):
                run_action(request)
            st.session_state.pending_confirmation = None
            st.rerun()
        elif cancelled:
            st.session_state.pending_confirmation = None
            st.toast("Action cancelled", icon="⚠️")
            st.rerun()
    
    elif st.session_state.last_result:
        show_request(st.session_state.last_result)
        show_result(st.session_state.last_result)
        if speak_replies:
            speak_result(st.session_state.last_result, voice)
    
    else:
        # Empty state — show instructions
        st.markdown("""
        <div class="result-card" style="text-align: center; padding: 40px;">
            <div style="font-size: 48px; margin-bottom: 16px;">🎙️</div>
            <div style="color: #888; font-size: 16px;">
                Record audio, upload a file, or type a command<br>
                to see the AI pipeline in action.
            </div>
            <br>
            <div style="color: #555; font-size: 13px;">
                <b>Example commands:</b><br>
                🐍 "Create a Python file with a sorting algorithm"<br>
                📝 "Make a new text file called my_notes"<br>
                📖 "Summarize this: [paste text here]"<br>
                💬 "What is machine learning?"
            </div>
        </div>
        """, unsafe_allow_html=True)


# ─── Bottom: Full History Table ────────────────────────────────────────────────
if st.session_state.history:
    st.divider()
    st.markdown("### 📋 Full Session History")
    
    history_data = []
    for item in st.session_state.history:
        history_data.append({
            "Time": item["timestamp"],
            "Transcription": item["transcription"][:60] + "..." if len(item["transcription"]) > 60 else item["transcription"],
            "Intent": item["intent"].replace("_", " ").title(),
            "Action": item["action"],
            "File": item.get("filename") or "—"
        })
    
    st.dataframe(history_data, width="stretch", hide_index=True)