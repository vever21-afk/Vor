import os
import aiofiles
import openai

openai.api_key = os.getenv("OPENAI_API_KEY")
if not openai.api_key:
    raise RuntimeError("OPENAI_API_KEY is empty — проверь файл .env")

SYSTEM_PROMPT = (
    "You are a warm, concise CBT/ACT-based mental well-being assistant. "
    "Never diagnose; avoid promises to 'cure'. Always suggest one 5-minute actionable step. "
    "If user mentions self-harm or suicidal intent, stop and show a safety protocol."
)

async def call_gpt(messages: list[dict]) -> str:
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + messages,
            temperature=0.6,
        )
        return resp.choices[0].message["content"].strip()
    except Exception as e:
        return f"Ошибка GPT: {e}"

async def transcribe_audio(file_path: str) -> str:
    try:
        with open(file_path, "rb") as f:
            tr = openai.Audio.transcriptions.create(
                model="whisper-1",
                file=f
            )
        # openai==0.28 может вернуть dict или объект
        return tr.get("text", "").strip() if isinstance(tr, dict) else getattr(tr, "text", "").strip()
    except Exception as e:
        return f"Ошибка распознавания: {e}"
