import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from telegram import Update, Bot
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
from app.config import get_settings
from app.database import get_db
from app.services.transcriber import transcribe_file, ALL_SUPPORTED
from app.services.summarizer import summarize_transcript

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB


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

    # Determine file object from message type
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

    db = get_db()
    record_id = None

    try:
        # Create pending record
        record = db.table("transcriptions").insert({
            "telegram_user_id": str(user.id),
            "telegram_username": user.username or user.first_name,
            "file_name": file_name,
            "file_type": Path(file_name).suffix.lower().lstrip("."),
            "status": "processing",
        }).execute()

        record_id = record.data[0]["id"]

        # Download file
        with tempfile.TemporaryDirectory() as tmp_dir:
            tg_file = await context.bot.get_file(file_obj.file_id)
            local_path = os.path.join(tmp_dir, file_name)
            await tg_file.download_to_drive(local_path)

            # Transcribe
            transcript, duration = await transcribe_file(local_path)

        # Summarize
        date_str = datetime.now(timezone.utc).strftime("%d %b %Y")
        mins = duration // 60
        secs = duration % 60
        duration_str = f"{mins}m {secs}s" if mins else f"{secs}s"

        summary = await summarize_transcript(transcript, date_str, duration_str)

        # Update record
        db.table("transcriptions").update({
            "transcript": transcript,
            "summary": summary,
            "duration_seconds": duration,
            "status": "done",
        }).eq("id", record_id).execute()

        # Delete processing message
        await processing_msg.delete()

        # Send summary
        await message.reply_text(
            f"📋 *CONSULTATION SUMMARY*\n\n{summary}",
            parse_mode="Markdown"
        )

        # Send transcript (split if too long)
        transcript_header = "📝 *FULL TRANSCRIPT*\n\n"
        max_len = 4096 - len(transcript_header)

        if len(transcript) <= max_len:
            await message.reply_text(
                f"{transcript_header}{transcript}",
                parse_mode="Markdown"
            )
        else:
            # Split into chunks
            chunks = [transcript[i:i+4000] for i in range(0, len(transcript), 4000)]
            for idx, chunk in enumerate(chunks):
                prefix = transcript_header if idx == 0 else f"📝 *TRANSCRIPT (cont. {idx+1})*\n\n"
                await message.reply_text(f"{prefix}{chunk}", parse_mode="Markdown")

    except Exception as e:
        error_msg = str(e)
        if record_id:
            db.table("transcriptions").update({
                "status": "failed",
                "error_message": error_msg[:500],
            }).eq("id", record_id).execute()

        await processing_msg.edit_text(
            f"❌ Processing failed: {error_msg[:200]}\n\nPlease try again."
        )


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
