from asyncio import get_event_loop
from concurrent.futures import ThreadPoolExecutor
from groq import Groq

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


def _summarize_sync(transcript: str, date: str, duration: str, api_key: str, system_prompt: str) -> str:
    client = Groq(api_key=api_key)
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


async def summarize_transcript(
    transcript: str,
    date: str,
    duration: str,
    api_key: str,
    system_prompt: str,
) -> str:
    loop = get_event_loop()
    return await loop.run_in_executor(
        _executor, _summarize_sync, transcript, date, duration, api_key, system_prompt
    )
