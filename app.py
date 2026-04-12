# app.py — Main Streamlit UI for the Voice AI Agent

import streamlit as st
import os
import time
import json
import tempfile
from pathlib import Path
from dotenv import load_dotenv

from stt import transcribe_audio
from intent_agent import classify_intent
from tools import execute_tool
from recorder import save_uploaded_audio, record_audio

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


# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown('<div class="header-title">🎙️ Voice AI Agent</div>', unsafe_allow_html=True)
st.markdown('<div class="header-sub">Speak. It listens. It acts.</div>', unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    
    # Recording duration slider
    recording_duration = st.slider(
        "Recording Duration (seconds)", 
        min_value=3, 
        max_value=15, 
        value=5
    )
    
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
                f'{item["transcription"][:50]}...</div>',
                unsafe_allow_html=True
            )
        if st.button("🗑️ Clear History"):
            st.session_state.history = []
            st.session_state.chat_history = []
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
    
    audio_file_path = None
    transcription_text = None
    
    # --- Microphone Tab ---
    with tab_mic:
        st.markdown("Click the button and speak clearly.")
        
        col_btn, col_info = st.columns([1, 1])
        with col_btn:
            if st.button("⏺️ Start Recording", use_container_width=True, type="primary"):
                with st.spinner(f"🎙️ Recording for {recording_duration} seconds... SPEAK NOW!"):
                    try:
                        audio_file_path = record_audio(duration=recording_duration)
                        st.session_state["last_audio"] = audio_file_path
                        st.success("✅ Recording complete!")
                    except Exception as e:
                        st.error(f"❌ Microphone error: {str(e)}")
                        st.info("💡 Try the 'Upload Audio' tab instead, or check your microphone permissions.")
        
        if "last_audio" in st.session_state and st.session_state["last_audio"]:
            st.audio(st.session_state["last_audio"])
            if st.button("🚀 Process Recording", use_container_width=True):
                audio_file_path = st.session_state["last_audio"]
                st.session_state["process_audio"] = audio_file_path
    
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
            if st.button("🚀 Process Upload", use_container_width=True, type="primary"):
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
        if st.button("🚀 Process Text", use_container_width=True, type="primary"):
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
        
        # ── Step 1: Transcription ──────────────────────────────────
        with st.container():
            st.markdown('<div class="result-card">', unsafe_allow_html=True)
            st.markdown('<div class="step-label">Step 1 — Speech to Text</div>', unsafe_allow_html=True)
            
            if process_audio:
                with st.spinner("🔄 Transcribing audio..."):
                    stt_result = transcribe_audio(process_audio)
                    
                if stt_result["success"]:
                    transcription = stt_result["text"]
                    st.markdown(f'<div class="step-content">💬 "{transcription}"</div>', unsafe_allow_html=True)
                    if stt_result.get("language"):
                        st.caption(f"Detected language: {stt_result['language']}")
                else:
                    st.error(f"❌ Transcription failed: {stt_result.get('error')}")
                    transcription = None
            else:
                transcription = process_text
                st.markdown(f'<div class="step-content">⌨️ "{transcription}"</div>', unsafe_allow_html=True)
                st.caption("(Text input — no transcription needed)")
            
            st.markdown('</div>', unsafe_allow_html=True)
        
        # ── Step 2: Intent Classification ─────────────────────────
        if transcription:
            with st.container():
                st.markdown('<div class="result-card">', unsafe_allow_html=True)
                st.markdown('<div class="step-label">Step 2 — Intent Detection</div>', unsafe_allow_html=True)
                
                with st.spinner("🧠 Analyzing intent..."):
                    intent_data = classify_intent(transcription)
                
                if intent_data.get("success"):
                    intent = intent_data.get("intent", "general_chat")
                    confidence = intent_data.get("confidence", "medium")
                    description = intent_data.get("description", "")
                    
                    intent_label = intent.replace("_", " ").title()
                    st.markdown(
                        f'<div class="intent-badge intent-{intent}">{intent_label}</div>',
                        unsafe_allow_html=True
                    )
                    st.markdown(f'<div class="step-content" style="margin-top:10px">{description}</div>', unsafe_allow_html=True)
                    
                    # Show intent details in expander
                    with st.expander("🔍 Full Intent Analysis"):
                        st.json(intent_data)
                    
                    confidence_colors = {"high": "🟢", "medium": "🟡", "low": "🔴"}
                    st.caption(f"Confidence: {confidence_colors.get(confidence, '⚪')} {confidence.title()}")
                else:
                    st.error("❌ Intent classification failed")
                    intent_data = {"intent": "general_chat"}
                
                st.markdown('</div>', unsafe_allow_html=True)
            
            # ── Human-in-the-Loop Confirmation ────────────────────
            intent = intent_data.get("intent", "general_chat")
            file_intents = ["create_file", "write_code"]
            
            proceed = True  # Default: proceed without confirmation
            
            if require_confirmation and intent in file_intents:
                with st.container():
                    st.markdown('<div class="result-card">', unsafe_allow_html=True)
                    st.markdown('<div class="step-label">Step 2.5 — Confirmation Required</div>', unsafe_allow_html=True)
                    
                    filename = intent_data.get("filename", "a new file")
                    st.markdown(f'<div class="step-content">🔒 This will <b>{intent.replace("_", " ")}</b>: <code>{filename}</code><br>Do you want to proceed?</div>', unsafe_allow_html=True)
                    
                    col_yes, col_no = st.columns(2)
                    with col_yes:
                        confirmed = st.button("✅ Yes, proceed", use_container_width=True, type="primary")
                    with col_no:
                        cancelled = st.button("❌ Cancel", use_container_width=True)
                    
                    if cancelled:
                        proceed = False
                        st.warning("⚠️ Action cancelled by user.")
                    elif not confirmed:
                        proceed = False
                        st.info("👆 Click 'Yes, proceed' to execute the action.")
                    
                    st.markdown('</div>', unsafe_allow_html=True)
            
            # ── Step 3: Tool Execution ─────────────────────────────
            if proceed and (not require_confirmation or intent not in file_intents or 
                           st.session_state.get("_confirmed")):
                
                # For non-file intents, always execute
                if intent not in file_intents or not require_confirmation:
                    with st.container():
                        st.markdown('<div class="result-card">', unsafe_allow_html=True)
                        st.markdown('<div class="step-label">Step 3 — Tool Execution</div>', unsafe_allow_html=True)
                        
                        with st.spinner("⚙️ Executing action..."):
                            result = execute_tool(
                                intent_data, 
                                transcription, 
                                st.session_state.chat_history
                            )
                        
                        if result["success"]:
                            action_name = result.get("action", "Unknown Action")
                            st.markdown(
                                f'<div class="step-content">⚡ Action: <b>{action_name}</b></div>',
                                unsafe_allow_html=True
                            )
                            if result.get("filename"):
                                st.markdown(
                                    f'<div class="step-content">📁 File: <code>output/{result["filename"]}</code></div>',
                                    unsafe_allow_html=True
                                )
                        else:
                            st.error(f"❌ Execution failed: {result.get('output')}")
                        
                        st.markdown('</div>', unsafe_allow_html=True)
                    
                    # ── Step 4: Final Output ───────────────────────────────
                    with st.container():
                        st.markdown('<div class="result-card">', unsafe_allow_html=True)
                        st.markdown('<div class="step-label">Step 4 — Output</div>', unsafe_allow_html=True)
                        
                        output_text = result.get("output", "No output")
                        st.markdown(f'<div class="step-content">{output_text}</div>', unsafe_allow_html=True)
                        
                        # Show generated code or file content
                        file_content = result.get("file_content")
                        if file_content and intent == "write_code":
                            st.markdown("**Generated Code:**")
                            lang = intent_data.get("language", "python")
                            st.code(file_content, language=lang.lower() if lang else "python")
                        
                        elif file_content and intent == "summarize":
                            st.markdown("**Summary saved to file** ✅")
                        
                        st.markdown('</div>', unsafe_allow_html=True)
                    
                    # ── Save to History ────────────────────────────────────
                    history_item = {
                        "transcription": transcription,
                        "intent": intent_data.get("intent", "unknown"),
                        "action": result.get("action", ""),
                        "output": result.get("output", ""),
                        "filename": result.get("filename"),
                        "timestamp": time.strftime("%H:%M:%S")
                    }
                    st.session_state.history.append(history_item)
                    
                    # Update chat history for memory
                    if intent == "general_chat":
                        st.session_state.chat_history.append({"role": "user", "content": transcription})
                        st.session_state.chat_history.append({"role": "assistant", "content": result.get("output", "")})
                    
                    # Rerun to update sidebar file list
                    st.rerun()
            
            elif proceed and intent in file_intents and require_confirmation:
                # They clicked Yes — store confirmation and reprocess
                # This is handled by the button logic above
                pass
    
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
    
    st.dataframe(history_data, use_container_width=True, hide_index=True)