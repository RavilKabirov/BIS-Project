"""Small LLM helper. Uses Groq (free tier, OpenAI-compatible API) via urllib,
so no extra dependency is needed.

Setup: get a free key at https://console.groq.com/keys and run
    export GROQ_API_KEY="gsk_..."
Optionally change the model: export AI_MODEL="openai/gpt-oss-120b"
"""
import json
import urllib.error
import urllib.request

from django.conf import settings

API_URL = "https://api.groq.com/openai/v1/chat/completions"


class AIError(Exception):
    pass


def _chat(system: str, prompt: str, *, json_mode: bool = False, max_tokens: int = 2000) -> str:
    if not settings.GROQ_API_KEY:
        raise AIError("AI is not configured: set the GROQ_API_KEY environment variable.")
    body = {
        "model": settings.AI_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_completion_tokens": max_tokens,
    }
    if settings.AI_MODEL in {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}:
        body["reasoning_effort"] = "low"
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "bis-project/1.0",  # default urllib UA is blocked by Cloudflare
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
        return data["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")[:300]
        raise AIError(f"AI provider error {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as exc:
        raise AIError("The AI service is unavailable right now.") from exc


def generate_questions(topic: str, difficulty: str, count: int = 5) -> list[dict]:
    """Return a list of {"text": str, "options": [str x4], "correct": int}."""
    system = (
        "You write multiple-choice test questions for teachers. "
        "Reply with a JSON object only."
    )
    prompt = (
        f"Topic: {topic}\nDifficulty: {difficulty}\nNumber of questions: {count}\n"
        'Return: {"questions": [{"text": "...", "options": ["a","b","c","d"], '
        '"correct": 0}]}\n'
        "Rules: exactly 4 options per question; 'correct' is the 0-based index of the "
        "single right option; options must be plausible; write in the same language as the topic."
    )
    try:
        raw = json.loads(_chat(system, prompt, json_mode=True, max_tokens=3000))
    except ValueError as exc:
        raise AIError("The AI returned an unreadable answer. Try again.") from exc

    clean = []
    for item in raw.get("questions", []):
        try:
            text = str(item["text"]).strip()
            options = [str(o).strip() for o in item["options"]]
            correct = int(item["correct"])
        except (KeyError, TypeError, ValueError):
            continue
        if text and len(options) == 4 and all(options) and 0 <= correct < 4:
            clean.append({"text": text, "options": options, "correct": correct})
    if not clean:
        raise AIError("The AI did not produce valid questions. Try again.")
    return clean[:count]


def teacher_advice(stats: dict) -> str:
    system = (
        "You are an assistant for a teacher. Using ONLY the statistics provided, "
        "give 3-5 short, concrete, actionable recommendations as a bullet list. "
        "Do not invent numbers. Answer in the language of the test title."
    )
    return _chat(system, json.dumps(stats, ensure_ascii=False), max_tokens=700).strip()
