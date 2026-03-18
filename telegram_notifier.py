"""
telegram_notifier.py — Kirim progress real-time ke user Telegram
- Progress: edit pesan yang sama (tidak spam)
- Hasil: kirim PDF ke Telegram, MD disimpan di output/
"""
from telegram import Bot
from telegram.constants import ParseMode
from config.settings import TELEGRAM_BOT_TOKEN


class TelegramNotifier:
    def __init__(self, chat_id: int):
        self.chat_id          = chat_id
        self.bot              = Bot(token=TELEGRAM_BOT_TOKEN)
        self._status_msg_id: int | None = None

    # ── Helper ────────────────────────────────────────────
    @staticmethod
    def _bar(current: int, total: int, length: int = 10) -> str:
        filled = int(length * current / total)
        pct    = int(100 * current / total)
        return f"`[{'█'*filled}{'░'*(length-filled)}] {pct}%`"

    # ── Kirim pesan biasa ─────────────────────────────────
    async def send(self, text: str) -> int:
        msg = await self.bot.send_message(
            chat_id=self.chat_id,
            text=text,
            parse_mode=ParseMode.MARKDOWN,
        )
        return msg.message_id

    # ── Update progress (edit pesan yang sama) ────────────
    async def send_progress(self, step: int, total: int, label: str, detail: str = ""):
        bar  = self._bar(step, total)
        text = (
            f"⚙️ *Memproses buku...*\n\n"
            f"{bar}\n"
            f"*Step {step}/{total}:* {label}\n"
        )
        if detail:
            text += f"_{detail}_"

        if self._status_msg_id:
            try:
                await self.bot.edit_message_text(
                    chat_id=self.chat_id,
                    message_id=self._status_msg_id,
                    text=text,
                    parse_mode=ParseMode.MARKDOWN,
                )
                return
            except Exception:
                pass  # Jika gagal edit, kirim baru

        msg = await self.bot.send_message(
            chat_id=self.chat_id,
            text=text,
            parse_mode=ParseMode.MARKDOWN,
        )
        self._status_msg_id = msg.message_id

    # ── Kirim pesan selesai + file ─────────────────────────
    async def send_done(self, result: dict):
        """Kirim ringkasan hasil dan file ke user."""

        # Hapus pesan progress lama
        if self._status_msg_id:
            try:
                await self.bot.delete_message(self.chat_id, self._status_msg_id)
            except Exception:
                pass

        pdf_available = result.get("pdf_available", False)
        file_info     = "📄 PDF" if pdf_available else "📝 Markdown (.md)"

        await self.send(
            f"🎉 *Buku selesai dibuat!*\n\n"
            f"📚 *{result.get('title', '')}*\n\n"
            f"📝 Total kata  : `{result.get('total_words', 0):,}`\n"
            f"📖 Total bab   : `{result.get('total_chapters', 0)}`\n"
            f"📦 Ukuran file : `{result.get('file_size_kb', 0):.1f} KB`\n"
            f"⏱️  Waktu proses: `{result.get('elapsed', 0):.0f} detik`\n\n"
            f"Format dikirim : {file_info}\n"
            f"File MD tersimpan di folder `output/` 👇"
        )

        # Kirim PDF jika tersedia, fallback ke MD
        if pdf_available and result.get("pdf_path"):
            await self.send_file(
                file_path=result["pdf_path"],
                caption=f"📄 *{result.get('title', 'Buku')}*\n_Format: PDF_",
            )
        elif result.get("md_path") or result.get("output_path"):
            md_path = result.get("md_path") or result.get("output_path")
            await self.send_file(
                file_path=md_path,
                caption=f"📝 *{result.get('title', 'Buku')}*\n_Format: Markdown (.md)_",
            )
            await self.send(
                "💡 *Tips konversi ke PDF:*\n\n"
                "Install pandoc lalu jalankan:\n"
                f"`pandoc {result.get('md_filename', 'buku.md')} -o buku.pdf`\n\n"
                "Download pandoc: https://pandoc.org/installing.html"
            )

    # ── Kirim file (PDF atau MD) ──────────────────────────
    async def send_file(self, file_path: str, caption: str = ""):
        with open(file_path, "rb") as f:
            await self.bot.send_document(
                chat_id=self.chat_id,
                document=f,
                caption=caption,
                parse_mode=ParseMode.MARKDOWN,
            )

    # ── Kirim error ───────────────────────────────────────
    async def send_error(self, error: str):
        if self._status_msg_id:
            try:
                await self.bot.delete_message(self.chat_id, self._status_msg_id)
            except Exception:
                pass

        # Pastikan error tidak kosong
        if not error or not error.strip():
            error = "Unknown error (tidak ada detail)"

        await self.send(
            f"❌ *Terjadi kesalahan!*\n\n"
            f"```\n{error}\n```\n\n"
            f"*Kemungkinan penyebab:*\n"
            f"• Saldo OpenRouter habis (402)\n"
            f"• Koneksi internet terputus\n"
            f"• Model tidak tersedia\n"
            f"• Token melebihi batas\n\n"
            f"Jalankan ulang dengan `/buat` — checkpoint akan lanjut dari step terakhir."
        )