import os
import subprocess
import tempfile
from asyncio import get_event_loop
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from groq import Groq
from app.config import get_settings

SUPPORTED_AUDIO = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".webm"}
SUPPORTED_VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".3gp"}
ALL_SUPPORTED = SUPPORTED_AUDIO | SUPPORTED_VIDEO

_executor = ThreadPoolExecutor(max_workers=4)


def _extract_audio(input_path: str, output_path: str) -> None:
    result = subprocess.run(
        ["ffmpeg", "-i", input_path, "-vn", "-ar", "16000", "-ac", "1", "-f", "mp3", output_path, "-y"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr}")


def _get_audio_duration(file_path: str) -> int:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", file_path],
        capture_output=True,
        text=True,
    )
    try:
        return int(float(result.stdout.strip()))
    except Exception:
        return 0


def _transcribe_sync(file_path: str) -> tuple[str, int]:
    """Blocking transcription — runs in thread executor."""
    settings = get_settings()
    client = Groq(api_key=settings.groq_api_key)
    ext = Path(file_path).suffix.lower()

    with tempfile.TemporaryDirectory() as tmp_dir:
        if ext in SUPPORTED_VIDEO:
            audio_path = os.path.join(tmp_dir, "audio.mp3")
            _extract_audio(file_path, audio_path)
        else:
            audio_path = file_path

        duration = _get_audio_duration(audio_path)

        with open(audio_path, "rb") as f:
            response = client.audio.transcriptions.create(
                file=(Path(audio_path).name, f),
                model="whisper-large-v3",
                language="en",
                response_format="text",
            )

    return str(response), duration


async def transcribe_file(file_path: str) -> tuple[str, int]:
    """
    Accepts any supported audio/video file.
    Returns (transcript_text, duration_seconds).
    Runs blocking I/O in a thread pool to avoid blocking the event loop.
    """
    loop = get_event_loop()
    return await loop.run_in_executor(_executor, _transcribe_sync, file_path)
