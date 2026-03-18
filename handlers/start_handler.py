"""
handlers/start_handler.py
"""
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from handlers.auth import authorized_only


@authorized_only
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.effective_user.first_name
    await update.message.reply_text(
        f"👋 Halo *{name}!*\n\n"
        f"Selamat datang di *AI Book Writer* 🤖📚\n\n"
        f"Bot ini bisa membuat buku apapun secara otomatis\n"
        f"menggunakan Multi-Agent AI.\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"*📖 Command:*\n\n"
        f"*1. Preview dulu (direkomendasikan):*\n"
        f"`/preview [judul]`\n"
        f"→ Lihat & revisi struktur bab sebelum buat\n\n"
        f"`/revisi [instruksi]`\n"
        f"→ Revisi outline setelah /preview\n\n"
        f"`/buat`\n"
        f"→ Konfirmasi & mulai buat buku\n\n"
        f"*2. Langsung buat:*\n"
        f"`/buat [judul]`\n"
        f"→ Langsung buat tanpa preview\n\n"
        f"`/status` — Cek proses berjalan\n"
        f"`/batal`  — Batalkan proses atau preview\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"*💡 Contoh alur lengkap:*\n"
        f"`/preview Belajar Java Dasar`\n"
        f"`/revisi tambah topik exception handling`\n"
        f"`/buat`\n\n"
        f"⏱️ Estimasi: 5–15 menit per buku\n"
        f"📄 Output: PDF (dikirim ke chat)\n"
        f"📝 Markdown: disimpan di folder output/\n",
        parse_mode=ParseMode.MARKDOWN,
    )