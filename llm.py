import os
import requests

# Module for communicateing with the local model Ollama

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat") 

MODEL = os.environ.get("AGENT_MODEL", "qwen2.5:7b") # The model can be switched by changing the environment variable
TEMPERATURE = float(os.environ.get("AGENT_TEMPERATURE", "0.3"))

def call_llm(messages, model=MODEL, temperature=TEMPERATURE): # Model can also be modified by switching the function's model parameter
    """Send the conversation to Ollama. Returns (reply_text, token_usage)."""
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": model,
            "messages": messages,
            "stream": False,
            "format": "json",  # asks Ollama to return valid JSON only
            "options": {"temperature": temperature},
        },
        timeout=300,
    )
    response.raise_for_status()
    data = response.json()
    usage = {
        "prompt_tokens": data.get("prompt_eval_count", 0),
        "completion_tokens": data.get("eval_count", 0),
    }
    return data["message"]["content"], usage


if __name__ == "__main__":
    print(f"Model: {MODEL}  |  Ollama: {OLLAMA_URL}")
    reply, usage = call_llm([
        {"role": "user", "content": 'Reply with the JSON object {"ok": true}'}
    ])
    print("Reply:", reply)
    print("Tokens:", usage)
