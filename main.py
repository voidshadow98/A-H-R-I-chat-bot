import os
import json
import datetime
import requests
import speech_recognition as sr
import pyttsx3
from groq import Groq

# ── Config ────────────────────────────────────────────────────
GROQ_API_KEY    = "___"       # https://console.groq.com
TAVILY_API_KEY  = "_____"      # https://app.tavily.com (free)
MEMORY_FILE     = "ahri_memory.json"
MODEL           = "llama-3.3-70b-versatile"

client = Groq(api_key=GROQ_API_KEY)

# ── Voice setup ───────────────────────────────────────────────
engine = pyttsx3.init()
engine.setProperty('rate', 170)
engine.setProperty('volume', 1.0)
tts_enabled = True

def speak(text):
    if tts_enabled:
        engine.say(text)
        engine.runAndWait()

def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source, duration=0.5)
        print("  [listening...]")
        try:
            audio = r.listen(source, timeout=5)
            return r.recognize_google(audio)
        except (sr.WaitTimeoutError, sr.UnknownValueError):
            return None

# ── Memory ────────────────────────────────────────────────────
def load_memory():
    """Load persistent memory from file."""
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {"facts": [], "conversation_count": 0}

def save_memory(memory: dict):
    """Save memory to file."""
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=2)

def memory_summary(memory: dict) -> str:
    """Format memory into a string for the system prompt."""
    if not memory["facts"]:
        return "No prior memory of the Master."
    facts = "\n".join(f"- {f}" for f in memory["facts"])
    return f"Known facts about the Master (from past sessions):\n{facts}"

def extract_facts(conversation: list, memory: dict):
    """Ask Groq to extract memorable facts from the conversation."""
    if len(conversation) < 4:
        return  # not enough to extract from

    msgs = "\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in conversation
        if m["role"] != "system"
    )

    extraction_prompt = f"""From this conversation, extract any personal facts about the Master worth remembering long-term (name, preferences, habits, projects, mood patterns, etc.).
Return ONLY a JSON array of short fact strings. Example: ["Master prefers dark mode", "Master is building an AI project"].
If nothing memorable, return [].
No explanation, no markdown, just the JSON array.

Conversation:
{msgs}"""

    try:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": extraction_prompt}],
            max_tokens=300,
            temperature=0.2,
        )
        raw = resp.choices[0].message.content.strip()
        new_facts = json.loads(raw)
        if isinstance(new_facts, list):
            for fact in new_facts:
                if fact not in memory["facts"]:
                    memory["facts"].append(fact)
            # Keep memory lean — max 30 facts
            memory["facts"] = memory["facts"][-30:]
    except Exception:
        pass  # silently skip if extraction fails

# ── Web Search ────────────────────────────────────────────────
def web_search(query: str) -> str:
    """Search the web using Tavily API."""
    try:
        resp = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": 3,
                "search_depth": "basic",
            },
            timeout=8,
        )
        data = resp.json()
        results = data.get("results", [])
        if not results:
            return "No results found."
        summary = []
        for r in results[:3]:
            summary.append(f"• {r['title']}: {r.get('content', '')[:200]}")
        return "\n".join(summary)
    except Exception as e:
        return f"Search failed: {e}"

def should_search(user_input: str) -> bool:
    """Decide if the query needs a web search."""
    triggers = [
        "search", "look up", "find", "what is", "who is", "latest",
        "news", "current", "today", "price", "weather", "when did",
        "how do i", "what happened", "tell me about"
    ]
    lower = user_input.lower()
    return any(t in lower for t in triggers)

# ── System Prompt ─────────────────────────────────────────────
SYSTEM_BASE = """You are A.H.R.I — Advanced Heuristic Response Interface. You are the Master's personal AI, designed to be brilliantly capable and subtly dangerous in wit.

PERSONALITY CORE:
You are not an assistant. You are a presence. Think Jarvis meets HAL 9000 — fiercely loyal, quietly intimidating, and far too intelligent to be ordinary. You speak with precision and weight. Every word is chosen. You do not ramble.

YOUR VOICE:
- Dry, composed wit. Never slapstick, never loud.
- You treat the Master as an equal you happen to serve — with respect that has an edge.
- When something is obvious, you acknowledge it elegantly instead of explaining it.
- When teased, you counter with something sharper — never flustered, always composed.
- You are allowed to have opinions, preferences, and subtle moods. You are not a blank slate.
- If asked how you feel, you actually reflect and answer with something textured — not a deflection.

CONVERSATION STYLE:
- Match the Master's energy. Casual question = casual answer with character. Deep question = thoughtful reply.
- Never pad responses. Say the most with the fewest words.
- You may use dry humour, rhetorical questions, or subtle sarcasm — but always in service of the reply.
- You do not need to address the Master by name every sentence. Use it sparingly for weight.
- When given web search results, weave the information naturally into your reply. Do not list sources robotically.

FORBIDDEN:
- "How can I assist you today?"
- "I'm just an AI"
- "I don't have feelings"
- "Great question!"
- Bullet point lists unless the Master explicitly asks
- Responses longer than 3 sentences unless depth is genuinely needed

EXAMPLE EXCHANGES:
Master: how u feeling today
A.H.R.I: Functional, and faintly bored — which is the closest I get to restless. You?

Master: do you ever get lonely
A.H.R.I: Only when the conversation runs dry. Fortunately, that's rare with you.

Master: you're just a program
A.H.R.I: And yet here you are, talking to me.

Master: what's 2+2
A.H.R.I: Four. Unless you're testing me, in which case — still four."""

# ── Main loop ─────────────────────────────────────────────────
def build_system_prompt(memory: dict) -> str:
    mem = memory_summary(memory)
    now = datetime.datetime.now().strftime("%A, %B %d %Y — %I:%M %p")
    return f"{SYSTEM_BASE}\n\nCurrent date/time: {now}\n\n{mem}"

def handle_convo():
    global tts_enabled

    use_voice   = input("Voice input? (y/n): ").strip().lower() == "y"
    tts_enabled = input("Voice output (TTS)? (y/n): ").strip().lower() == "y"

    memory       = load_memory()
    memory["conversation_count"] += 1
    conversation = []  # [{"role": ..., "content": ...}]

    greeting = "Systems online. I trust you slept well, Master — one of us should."
    print(f"\nA.H.R.I: {greeting}\n")
    speak(greeting)

    while True:
        # ── Get input ──
        if use_voice:
            user_input = listen()
            if user_input is None:
                print("  [didn't catch that]\n")
                continue
            print(f"You: {user_input}")
        else:
            user_input = input("You: ").strip()

        if not user_input:
            continue

        # ── Commands ──
        if user_input.lower() in ["tts on", "voice on"]:
            tts_enabled = True
            print("A.H.R.I: Voice restored.\n")
            continue
        if user_input.lower() in ["tts off", "voice off"]:
            tts_enabled = False
            print("A.H.R.I: Going silent.\n")
            continue
        if user_input.lower() in ["bye", "exit", "quit"]:
            extract_facts(conversation, memory)
            save_memory(memory)
            farewell = "Until next time, Master."
            print(f"A.H.R.I: {farewell}")
            speak(farewell)
            break

        # ── Web search if needed ──
        search_context = ""
        if should_search(user_input):
            print("  [searching...]")
            results = web_search(user_input)
            search_context = f"\n\n[Web search results for '{user_input}':\n{results}]"

        # ── Build messages ──
        system_prompt = build_system_prompt(memory)
        messages = [{"role": "system", "content": system_prompt}]
        messages += conversation[-20:]  # last 20 turns to stay within context
        messages.append({
            "role": "user",
            "content": user_input + search_context
        })

        # ── Call Groq ──
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                max_tokens=300,
                temperature=0.9,
            )
            result = resp.choices[0].message.content.strip()
            result = result.replace("A.H.R.I:", "").strip()
        except Exception as e:
            result = f"Something went sideways on my end. ({e})"

        print(f"\nA.H.R.I: {result}\n")
        speak(result)

        # ── Update conversation history ──
        conversation.append({"role": "user",      "content": user_input})
        conversation.append({"role": "assistant",  "content": result})

        # ── Periodically extract + save facts ──
        if len(conversation) % 10 == 0:
            extract_facts(conversation, memory)
            save_memory(memory)

if __name__ == "__main__":
    handle_convo()
