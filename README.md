# A.H.R.I — Advanced Heuristic Response Interface

> *"Systems online. I trust you slept well, Master — one of us should."*

A personal AI assistant with a Jarvis-meets-HAL-9000 personality. Built to be fast, witty, and actually useful.

## Features
- **Conversational AI** powered by Groq (llama-3.3-70b) — near-instant responses
- **Persistent memory** — remembers facts about you across sessions
- **Live web search** — pulls real-time info via Tavily when needed
- **Voice I/O** — speech recognition input and TTS output, both toggleable

## Setup

### 1. Install dependencies
pip install groq requests tavily-python speechrecognition pyttsx3 python-dotenv

### 2. Add your API keys
Create a `.env` file in the project root:
GROQ_API_KEY=your_key_here
TAVILY_API_KEY=your_key_here

Get them free at:
- Groq: console.groq.com
- Tavily: app.tavily.com

### 3. Run
python main.py

## Commands
| Command | Effect |
|---------|--------|
| `tts on` / `tts off` | Toggle voice output |
| `voice on` / `voice off` | Toggle voice output |
| `bye` / `exit` / `quit` | End session and save memory |

## Stack
- **LLM:** Groq API (llama-3.3-70b-versatile)
- **Search:** Tavily API
- **Voice:** SpeechRecognition + pyttsx3
- **Memory:** JSON with auto fact extraction
