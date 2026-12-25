# intent_agent.py — Uses an LLM (set in config.py) to understand what the user wants

import os
import json
import re
from groq import Groq
from config import LLM_MODEL, LLM_OPTIONS

# The instructions we give to the AI about how to classify intents
SYSTEM_PROMPT = """You are an intelligent intent classification agent. 
Analyze the user's text and respond ONLY with a valid JSON object (no extra text).

Classify the intent into one of these categories:
- "create_file": User wants to create a new file or folder
- "write_code": User wants code written/generated to a file
- "summarize": User wants text summarized
- "general_chat": General question or conversation

Your response must be EXACTLY this JSON structure:
{
  "intent": "one of the four intents above",
  "confidence": "high/medium/low",
  "filename": "suggested filename if applicable, else null",
  "language": "programming language if write_code intent, else null",
  "description": "brief description of what to do",
  "content_request": "detailed description of what content/code to generate",
  "text_to_summarize": "the text to summarize if summarize intent, else null",
  "multiple_intents": false
}

Examples:
- "Create a Python file with a hello world function" → intent: write_code, filename: hello_world.py, language: python
- "Make a new text file called notes" → intent: create_file, filename: notes.txt
- "Summarize this: The quick brown fox..." → intent: summarize
- "What is machine learning?" → intent: general_chat
"""

def classify_intent(user_text: str) -> dict:
    """
    Sends user text to the LLM and gets back a structured intent classification.
    """
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    
    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text}
            ],
            temperature=0.1,  # Low temperature = more consistent/predictable responses
            max_tokens=2000,
            extra_body=LLM_OPTIONS,
        )
        
        raw_response = response.choices[0].message.content.strip()
        
        # Clean up the response — sometimes AI adds ```json ``` around it
        raw_response = re.sub(r'```json\s*', '', raw_response)
        raw_response = re.sub(r'```\s*', '', raw_response)
        
        intent_data = json.loads(raw_response)
        intent_data["success"] = True
        return intent_data
        
    except json.JSONDecodeError:
        # If AI didn't return valid JSON, default to general chat
        return {
            "success": True,
            "intent": "general_chat",
            "confidence": "low",
            "filename": None,
            "language": None,
            "description": "Could not classify intent clearly",
            "content_request": user_text,
            "text_to_summarize": None,
            "multiple_intents": False
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "intent": "general_chat"
        }


def execute_general_chat(user_text: str, chat_history: list) -> str:
    """
    For general chat intent — just have a conversation with the user.
    """
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    
    messages = [
        {
            "role": "system",
            "content": "You are a helpful AI assistant. Answer clearly and concisely."
        }
    ]
    
    # Add chat history for memory/context
    for msg in chat_history[-6:]:  # Last 6 messages for context
        messages.append(msg)
    
    messages.append({"role": "user", "content": user_text})
    
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        temperature=0.7,
        max_tokens=3000,
        extra_body=LLM_OPTIONS,
    )
    
    return response.choices[0].message.content


def generate_code(language: str, description: str) -> str:
    """
    Generates code based on the description and language.
    """
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": f"""You are an expert {language} programmer. 
                Generate clean, well-commented, production-ready code.
                Return ONLY the code with no explanation or markdown fences.
                Include helpful comments in the code itself."""
            },
            {
                "role": "user",
                "content": f"Write {language} code for: {description}"
            }
        ],
        temperature=0.2,
        max_tokens=6000,
        extra_body=LLM_OPTIONS,
    )
    
    code = response.choices[0].message.content
    # Remove markdown code fences if present
    code = re.sub(r'```\w*\n?', '', code)
    code = re.sub(r'```\n?', '', code)
    return code.strip()


def generate_summary(text: str) -> str:
    """
    Summarizes the given text.
    """
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": """You are a summarization expert. Create clear, concise summaries.
                Structure your summary with:
                - Main Point
                - Key Details (3-5 bullet points)
                - Conclusion"""
            },
            {
                "role": "user",
                "content": f"Summarize this text:\n\n{text}"
            }
        ],
        temperature=0.3,
        max_tokens=3000,
        extra_body=LLM_OPTIONS,
    )
    
    return response.choices[0].message.content