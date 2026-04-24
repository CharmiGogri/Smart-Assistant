from asyncio import get_event_loop
from concurrent.futures import ThreadPoolExecutor
from groq import Groq
from app.config import get_settings
from app.database import get_db

_executor = ThreadPoolExecutor(max_workers=4)

DEFAULT_SUMMARY_FORMAT = """You are a clinical nutritionist assistant.
Summarize the following consultation transcript using this exact format:

**Client:** [name if mentioned, otherwise Unknown]
**Date:** {date}
**Duration:** {duration}

**Chief Complaint**
[What the client came in for]

**Dietary Assessment**
[Current eating habits, deficiencies, patterns discussed]

**Recommendations**
[Specific advice given by the nutritionist]

**Follow-up**
[Next steps or follow-up plan]

Keep it professional, concise, and clinically relevant."""


def _get_summary_format() -> str:
    try:
        db = get_db()
        result = db.table("settings").select("value").eq("key", "summary_format").execute()
        if result.data:
            return result.data[0]["value"]
    except Exception:
        pass
    return DEFAULT_SUMMARY_FORMAT


def _summarize_sync(transcript: str, date: str, duration: str) -> str:
    """Blocking summarization — runs in thread executor."""
    settings = get_settings()
    client = Groq(api_key=settings.groq_api_key)
    system_prompt = _get_summary_format().format(date=date, duration=duration)

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Transcript:\n\n{transcript}"},
        ],
        temperature=0.3,
        max_tokens=1024,
    )
    return response.choices[0].message.content


async def summarize_transcript(transcript: str, date: str, duration: str) -> str:
    loop = get_event_loop()
    return await loop.run_in_executor(_executor, _summarize_sync, transcript, date, duration)
