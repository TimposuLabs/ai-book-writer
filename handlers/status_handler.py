"""
handlers/status_handler.py
"""
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from handlers.auth import authorized_only
from handlers.buat_handler import _tasks


@authorized_only
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    task    = _tasks.get(chat_id)

    if task and not task.done():
        await update.message.reply_text(
            "⚙️ *Status: Sedang Berjalan*\n\n"
            "Pipeline sedang memproses bukumu.\n"
            "Kamu akan dapat notifikasi otomatis tiap tahap selesai.\n\n"
            "Gunakan /batal untuk menghentikan.",
            parse_mode=ParseMode.MARKDOWN,
        )
    else:
        await update.message.reply_text(
            "✅ *Status: Tidak ada proses aktif*\n\n"
            "Gunakan `/buat [judul]` untuk membuat buku baru.",
            parse_mode=ParseMode.MARKDOWN,
        )