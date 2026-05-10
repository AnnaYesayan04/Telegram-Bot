from __future__ import annotations

import asyncio
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from agents.orchestrator import TeachingPackage, build_package, ingest_slides, research_topic
from config import load_dotenv
from tools.email import EmailNotConfigured, send_email
from tools.logging_status import EventLog
from tools.slides import SlideDeck
from tools.web_search import format_results


@dataclass
class UserState:
    deck: SlideDeck | None = None
    slide_summary: str | None = None
    latest_package: TeachingPackage | None = None
    approved: bool = False
    recipient_email: str | None = None
    log: EventLog = field(default_factory=EventLog)


STATES: dict[int, UserState] = {}
DATA_DIR = Path("data")


def state_for(update: Update) -> UserState:
    user_id = update.effective_user.id if update.effective_user else 0
    return STATES.setdefault(user_id, UserState())


def _split_plan_args(text: str) -> tuple[int, str, str, str]:
    parts = text.split()
    if len(parts) < 5:
        raise ValueError("Usage: /plan 90 beginner NLP students English teacher@example.com")
    duration = int(parts[1])
    email = parts[-1].strip()
    language = parts[-2]
    audience = " ".join(parts[2:-2])
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise ValueError("Please provide a valid recipient email.")
    return duration, audience, language, email


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = (
        "Hi. I turn lecture slides into a teaching package using a local CPU LLM.\n\n"
        "Example:\n"
        "1. Upload a PDF or PPTX slide deck.\n"
        "2. Send /plan 90 beginner NLP students English teacher@example.com\n"
        "3. Review the preview and approve it.\n"
        "4. Send /send to email the package.\n\n"
        "Use /help for all commands."
    )
    await update.message.reply_text(message)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "/start - introduce the bot\n"
        "/help - list commands and limitations\n"
        "/plan <minutes> <audience words> <language> <email> - generate from uploaded slides\n"
        "/research <topic> - find supporting web resources\n"
        "/status - show uploaded files, state, and errors\n"
        "/send - send the approved package by email\n\n"
        "Limitations: PDF/PPTX slides must contain extractable text. Email needs SMTP env vars. "
        "The LLM runs locally from LLM_MODEL_PATH on CPU."
    )


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = state_for(update)
    document = update.message.document
    if not document or Path(document.file_name).suffix.lower() not in {".pdf", ".pptx"}:
        await update.message.reply_text("Please upload a text-based PDF or PPTX slide deck.")
        return

    user_id = update.effective_user.id
    user_dir = DATA_DIR / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / document.file_name

    await update.message.chat.send_action(ChatAction.UPLOAD_DOCUMENT)
    try:
        telegram_file = await document.get_file()
        await telegram_file.download_to_drive(custom_path=target)
        deck, summary = await asyncio.to_thread(ingest_slides, target)
    except Exception as exc:
        state.log.error(f"Slide ingestion failed: {exc}")
        await update.message.reply_text(f"Could not parse the slide deck: {exc}")
        return

    state.deck = deck
    state.slide_summary = summary
    state.latest_package = None
    state.approved = False
    state.log.add(f"Uploaded and parsed {document.file_name} with {len(deck.chunks)} pages.")
    await update.message.reply_text(
        f"Parsed {document.file_name} with {len(deck.chunks)} pages.\n\nSlide summary:\n{summary[:2500]}"
    )


async def handle_invalid_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = state_for(update)
    document = update.message.document
    file_name = document.file_name if document and document.file_name else "this file"
    state.log.error(f"Rejected unsupported file: {file_name}")
    await update.message.reply_text(
        "Invalid input. Please upload a text-based PDF slide deck only. "
        "Supported formats are .pdf and .pptx. DOCX, images, and scanned files are not supported."
    )


async def plan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = state_for(update)
    if not state.deck:
        await update.message.reply_text("Upload a PDF or PPTX slide deck first.")
        return
    try:
        duration, audience, language, recipient = _split_plan_args(update.message.text)
    except Exception as exc:
        await update.message.reply_text(str(exc))
        return

    state.recipient_email = recipient
    state.approved = False
    await update.message.reply_text("Generating the lesson package. This can take a few minutes on CPU.")
    await update.message.chat.send_action(ChatAction.TYPING)
    try:
        package = await asyncio.to_thread(
            build_package,
            state.deck,
            duration,
            audience,
            language,
            recipient,
        )
    except Exception as exc:
        state.log.error(f"Planning failed: {exc}")
        await update.message.reply_text(f"Planning failed: {exc}")
        return

    state.latest_package = package
    state.log.add("Generated lesson package preview.")
    preview = package.markdown[:3500]
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("Approve", callback_data="approve"), InlineKeyboardButton("Revise", callback_data="reject")]]
    )
    await update.message.reply_text(
        f"Preview:\n\n{preview}\n\nApprove this package before email sending.",
        reply_markup=keyboard,
    )


async def research(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = state_for(update)
    query = update.message.text.partition(" ")[2].strip()
    if not query and state.slide_summary:
        query = state.slide_summary[:300]
    if not query:
        await update.message.reply_text("Usage: /research <topic>")
        return
    try:
        results, _ = await asyncio.to_thread(research_topic, query, 5)
    except Exception as exc:
        state.log.error(f"Web search failed: {exc}")
        await update.message.reply_text(f"Web search failed: {exc}")
        return
    state.log.add(f"Web research completed for: {query[:80]}")
    await update.message.reply_text(format_results(results)[:3500])


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = state_for(update)
    deck_status = "No slide deck uploaded."
    if state.deck:
        deck_status = f"Current deck: {state.deck.path.name}, {len(state.deck.chunks)} parsed pages."
    package_status = "Package: approved." if state.approved else "Package: not approved."
    if not state.latest_package:
        package_status = "Package: not generated."
    await update.message.reply_text(f"{deck_status}\n{package_status}\nRecipient: {state.recipient_email or 'not set'}\n\n{state.log.render()}")


async def send(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    state = state_for(update)
    if not state.latest_package:
        await update.message.reply_text("No generated package yet. Use /plan first.")
        return
    if not state.approved:
        await update.message.reply_text("Please approve the preview before sending.")
        return
    if not state.recipient_email:
        await update.message.reply_text("No recipient email is set. Run /plan again with an email.")
        return
    try:
        await asyncio.to_thread(
            send_email,
            state.recipient_email,
            "Generated NLP Teaching Package",
            state.latest_package.email_body,
            state.latest_package.markdown,
        )
    except EmailNotConfigured as exc:
        state.log.error(f"Email not configured: {exc}")
        await update.message.reply_text(f"Email is not configured: {exc}")
        return
    except Exception as exc:
        state.log.error(f"Email send failed: {exc}")
        await update.message.reply_text(f"Email send failed: {exc}")
        return
    state.log.add(f"Sent package to {state.recipient_email}.")
    await update.message.reply_text(f"Sent the approved package to {state.recipient_email}.")


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    state = state_for(update)
    if query.data == "approve":
        state.approved = True
        state.log.add("User approved package preview.")
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("Approved. Use /send when you are ready to email it.")
    else:
        state.approved = False
        state.log.add("User requested revision.")
        await query.message.reply_text("Not approved. Run /plan again with adjusted audience, duration, or language.")


def main() -> None:
    load_dotenv()
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing. Copy .env.example to .env and fill it in.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("plan", plan))
    app.add_handler(CommandHandler("research", research))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("send", send))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(MessageHandler(filters.Document.FileExtension("pdf") | filters.Document.FileExtension("pptx"), handle_document))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_invalid_document))
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
