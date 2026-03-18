"""
bot.py — Telegram Bot entry point
Jalankan: python bot.py
Stop    : Ctrl+C
"""
import sys
import os
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from telegram import Update, BotCommand
from telegram.ext import (
    Application, CommandHandler,
    MessageHandler, ContextTypes, filters,
)
from config.settings import TELEGRAM_BOT_TOKEN
from handlers import start_handler, buat_handler, status_handler, message_handler
from handlers import preview_handler

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ]
)

# Redam log INFO yang tidak penting dari library telegram
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log semua error yang tidak tertangani."""
    import traceback
    logger = logging.getLogger(__name__)
    tb = "".join(traceback.format_exception(
        type(context.error), context.error, context.error.__traceback__
    ))
    logger.error(f"Unhandled exception:\n{tb}")


async def post_init(app: Application):
    await app.bot.set_my_commands([
        BotCommand("start",   "Mulai & lihat panduan"),
        BotCommand("preview", "Preview struktur buku — /preview [judul]"),
        BotCommand("revisi",  "Revisi struktur buku — /revisi [instruksi]"),
        BotCommand("buat",    "Buat buku — /buat [judul] atau konfirmasi preview"),
        BotCommand("status",  "Cek status proses"),
        BotCommand("batal",   "Batalkan proses atau preview aktif"),
    ])
    print("✅ Bot siap! Command menu terdaftar.")


def main():
    app = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .read_timeout(30)
        .write_timeout(30)
        .connect_timeout(15)
        .pool_timeout(15)
        .build()
    )

    # Command handlers
    app.add_handler(CommandHandler("start",   start_handler.handle))
    app.add_handler(CommandHandler("preview", preview_handler.handle_preview))
    app.add_handler(CommandHandler("revisi",  preview_handler.handle_revisi))
    app.add_handler(CommandHandler("buat",    buat_handler.handle))
    app.add_handler(CommandHandler("status",  status_handler.handle))
    app.add_handler(CommandHandler("batal",   buat_handler.handle_cancel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler.handle))

    # Global error handler
    app.add_error_handler(error_handler)

    print("🤖 AI Book Writer Bot dimulai...")
    print("   Tekan Ctrl+C untuk berhenti\n")

    try:
        app.run_polling(allowed_updates=Update.ALL_TYPES)
    except KeyboardInterrupt:
        print("\n⛔ Bot dihentikan oleh user (Ctrl+C)")


if __name__ == "__main__":
    main()