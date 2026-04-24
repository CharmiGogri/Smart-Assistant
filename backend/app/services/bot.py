import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
from sqlalchemy import select
from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models.db_models import Transcription, Setting
from app.services.transcriber import transcribe_file, ALL_SUPPORTED
from app.services.summarizer import summarize_transcript, DEFAULT_SUMMARY_FORMAT

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB


async def _get_setting(key: str) -> str | None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Setting).where(Setting.key == key))
        setting = result.scalar_one_or_none()
        return setting.value if setting else None


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Hello! I'm the Nutrition Consultation Assistant.\n\n"
        "Send me any audio or video file (MP3, MP4, OGG, M4A, MOV, etc.) "
        "and I'll transcribe it and generate a clinical summary.\n\n"
        "Max file size: 20MB"
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📋 *How to use:*\n\n"
        "1. Record your consultation call\n"
        "2. Send the file here (audio or video)\n"
        "3. Wait ~30-60 seconds\n"
        "4. Receive your summary + full transcript\n\n"
        "*Supported formats:* MP3, MP4, OGG, WAV, M4A, MOV, WEBM, 3GP, FLAC",
        parse_mode="Markdown"
    )


async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    user = message.from_user
    file_obj = None
    file_name = "file"

    if message.audio:
        file_obj = message.audio
        file_name = message.audio.file_name or f"audio_{message.audio.file_id[:8]}.mp3"
    elif message.voice:
        file_obj = message.voice
        file_name = f"voice_{message.voice.file_id[:8]}.ogg"
    elif message.video:
        file_obj = message.video
        file_name = message.video.file_name or f"video_{message.video.file_id[:8]}.mp4"
    elif message.video_note:
        file_obj = message.video_note
        file_name = f"videonote_{message.video_note.file_id[:8]}.mp4"
    elif message.document:
        file_obj = message.document
        file_name = message.document.file_name or "document"
        ext = Path(file_name).suffix.lower()
        if ext not in ALL_SUPPORTED:
            await message.reply_text(
                f"Unsupported file type: {ext}\n"
                f"Supported: {', '.join(sorted(ALL_SUPPORTED))}"
            )
            return

    if not file_obj:
        await message.reply_text("Please send an audio or video file.")
        return

    if file_obj.file_size and file_obj.file_size > MAX_FILE_SIZE:
        await message.reply_text("File too large. Maximum size is 20MB.")
        return

    processing_msg = await message.reply_text("⏳ Processing your file... This may take up to 60 seconds.")

    record_id = None
    try:
        # Fetch API key and summary format from DB (fall back to env vars)
        settings = get_settings()
        groq_api_key = await _get_setting("groq_api_key") or settings.groq_api_key
        summary_format = await _get_setting("summary_format") or DEFAULT_SUMMARY_FORMAT

        if not groq_api_key:
            raise RuntimeError("Groq API key is not configured. Ask your admin to set it in the admin panel.")

        async with AsyncSessionLocal() as session:
            record = Transcription(
                telegram_user_id=str(user.id),
                telegram_username=user.username or user.first_name,
                file_name=file_name,
                file_type=Path(file_name).suffix.lower().lstrip("."),
                status="processing",
            )
            session.add(record)
            await session.commit()
            await session.refresh(record)
            record_id = record.id

        # Download and transcribe
        with tempfile.TemporaryDirectory() as tmp_dir:
            tg_file = await context.bot.get_file(file_obj.file_id)
            local_path = os.path.join(tmp_dir, file_name)
            await tg_file.download_to_drive(local_path)
            transcript, duration = await transcribe_file(local_path, groq_api_key)

        # Summarize
        date_str = datetime.now(timezone.utc).strftime("%d %b %Y")
        mins, secs = divmod(duration, 60)
        duration_str = f"{mins}m {secs}s" if mins else f"{secs}s"

        system_prompt = summary_format.format(date=date_str, duration=duration_str)
        summary = await summarize_transcript(transcript, date_str, duration_str, groq_api_key, system_prompt)

        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Transcription).where(Transcription.id == record_id))
            rec = result.scalar_one()
            rec.transcript = transcript
            rec.summary = summary
            rec.duration_seconds = duration
            rec.status = "done"
            await session.commit()

        await processing_msg.delete()

        await message.reply_text(f"📋 *CONSULTATION SUMMARY*\n\n{summary}", parse_mode="Markdown")

        transcript_header = "📝 *FULL TRANSCRIPT*\n\n"
        if len(transcript) <= (4096 - len(transcript_header)):
            await message.reply_text(f"{transcript_header}{transcript}", parse_mode="Markdown")
        else:
            chunks = [transcript[i:i + 4000] for i in range(0, len(transcript), 4000)]
            for idx, chunk in enumerate(chunks):
                prefix = transcript_header if idx == 0 else f"📝 *TRANSCRIPT (cont. {idx + 1})*\n\n"
                await message.reply_text(f"{prefix}{chunk}", parse_mode="Markdown")

    except Exception as e:
        error_msg = str(e)
        if record_id:
            async with AsyncSessionLocal() as session:
                result = await session.execute(select(Transcription).where(Transcription.id == record_id))
                rec = result.scalar_one_or_none()
                if rec:
                    rec.status = "failed"
                    rec.error_message = error_msg[:500]
                    await session.commit()

        await processing_msg.edit_text(f"❌ Processing failed: {error_msg[:200]}\n\nPlease try again.")


def build_application() -> Application:
    settings = get_settings()
    app = Application.builder().token(settings.telegram_bot_token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(MessageHandler(
        filters.AUDIO | filters.VOICE | filters.VIDEO | filters.VIDEO_NOTE | filters.Document.ALL,
        handle_file
    ))
    return app
