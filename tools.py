# tools.py — Executes the actions (file creation, code writing, etc.)

import os
from pathlib import Path
from datetime import datetime
from intent_agent import generate_code, generate_summary, execute_general_chat

# SAFETY: All files will only be created inside this folder
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def safe_filename(filename: str) -> str:
    """Makes sure the filename is safe and inside the output folder."""
    # Remove any path traversal attempts like ../
    filename = os.path.basename(filename)
    # If no extension, add .txt
    if '.' not in filename:
        filename = filename + '.txt'
    return filename


def unique_path(filename: str) -> Path:
    """Returns a path in the output folder that never overwrites an existing file.
    If notes.txt exists, returns notes_1.txt, then notes_2.txt, and so on."""
    path = OUTPUT_DIR / safe_filename(filename)
    stem, suffix = path.stem, path.suffix
    counter = 1
    while path.exists():
        path = OUTPUT_DIR / f"{stem}_{counter}{suffix}"
        counter += 1
    return path


def tool_create_file(intent_data: dict) -> dict:
    """Creates an empty file or folder in the output directory."""
    filename = intent_data.get("filename") or "new_file.txt"
    file_path = unique_path(filename)
    filename = file_path.name
    
    try:
        # Create the file (empty)
        file_path.touch(exist_ok=False)
        
        return {
            "success": True,
            "action": "File Created",
            "file_path": str(file_path),
            "filename": filename,
            "output": f"✅ Successfully created empty file: `output/{filename}`",
            "file_content": ""
        }
    except Exception as e:
        return {
            "success": False,
            "action": "File Creation Failed",
            "output": f"❌ Error creating file: {str(e)}"
        }


def tool_write_code(intent_data: dict) -> dict:
    """Generates code using AI and writes it to a file."""
    language = intent_data.get("language") or "python"
    description = intent_data.get("content_request") or intent_data.get("description", "")
    filename = intent_data.get("filename")
    
    # Auto-generate filename if not provided
    if not filename:
        ext_map = {
            "python": ".py", "javascript": ".js", "java": ".java",
            "c++": ".cpp", "c": ".c", "html": ".html", "css": ".css",
            "typescript": ".ts", "go": ".go", "rust": ".rs", "sql": ".sql"
        }
        ext = ext_map.get(language.lower(), ".txt")
        timestamp = datetime.now().strftime("%H%M%S")
        filename = f"generated_code_{timestamp}{ext}"
    
    file_path = unique_path(filename)
    filename = file_path.name
    
    try:
        # Generate the code using AI
        code_content = generate_code(language, description)
        
        # Write to file
        with open(file_path, 'x', encoding='utf-8') as f:
            f.write(code_content)
        
        return {
            "success": True,
            "action": "Code Generated & Saved",
            "file_path": str(file_path),
            "filename": filename,
            "output": f"✅ Generated {language} code and saved to `output/{filename}`",
            "file_content": code_content
        }
    except Exception as e:
        return {
            "success": False,
            "action": "Code Generation Failed",
            "output": f"❌ Error generating code: {str(e)}"
        }


def tool_summarize(intent_data: dict, user_text: str) -> dict:
    """Summarizes text."""
    # The text to summarize could be explicitly in intent_data or in the full user text
    text_to_summarize = intent_data.get("text_to_summarize") or user_text
    
    try:
        summary = generate_summary(text_to_summarize)
        
        # Optionally save the summary to a file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"summary_{timestamp}.txt"
        file_path = OUTPUT_DIR / filename
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"SUMMARY\n{'='*50}\n{summary}\n\n")
            f.write(f"ORIGINAL TEXT\n{'='*50}\n{text_to_summarize}")
        
        return {
            "success": True,
            "action": "Text Summarized",
            "file_path": str(file_path),
            "filename": filename,
            "output": summary,
            "file_content": summary
        }
    except Exception as e:
        return {
            "success": False,
            "action": "Summarization Failed",
            "output": f"❌ Error summarizing: {str(e)}"
        }


def tool_general_chat(intent_data: dict, user_text: str, chat_history: list) -> dict:
    """Handles general conversation."""
    try:
        response = execute_general_chat(user_text, chat_history)
        
        return {
            "success": True,
            "action": "Chat Response",
            "file_path": None,
            "filename": None,
            "output": response,
            "file_content": None
        }
    except Exception as e:
        return {
            "success": False,
            "action": "Chat Failed",
            "output": f"❌ Error in chat: {str(e)}"
        }


def execute_tool(intent_data: dict, user_text: str, chat_history: list = []) -> dict:
    """
    Main dispatcher — looks at the intent and calls the right tool.
    """
    intent = intent_data.get("intent", "general_chat")
    
    if intent == "create_file":
        return tool_create_file(intent_data)
    elif intent == "write_code":
        return tool_write_code(intent_data)
    elif intent == "summarize":
        return tool_summarize(intent_data, user_text)
    elif intent == "general_chat":
        return tool_general_chat(intent_data, user_text, chat_history)
    else:
        return tool_general_chat(intent_data, user_text, chat_history)

