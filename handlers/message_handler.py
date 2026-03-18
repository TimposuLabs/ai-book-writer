"""
handlers/message_handler.py — pesan biasa bukan command
"""
from telegram import Update
from telegram.ext import ContextTypes
from handlers.auth import authorized_only


@authorized_only
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "💡 Gunakan command:\n\n"
        "/buat [judul] — buat buku baru\n"
        "/status       — cek status proses\n"
        "/batal        — batalkan proses\n"
        "/start        — panduan lengkap"
    )
