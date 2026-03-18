"""
handlers/buat_handler.py — /buat dan /batal

Dua mode:
  1. /buat [judul]  → langsung buat buku tanpa preview
  2. /buat          → konfirmasi dari /preview (pakai outline yang sudah disetujui)
"""
import asyncio
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from handlers.auth import authorized_only
from telegram_notifier import TelegramNotifier
from pipeline import run as run_pipeline

# {chat_id: asyncio.Task}
_tasks: dict[int, asyncio.Task] = {}


def _is_busy(chat_id: int) -> bool:
    return chat_id in _tasks and not _tasks[chat_id].done()


@authorized_only
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    # Cek apakah ada proses yang sedang berjalan
    if _is_busy(chat_id):
        await update.message.reply_text(
            "⚠️ Masih ada proses berjalan!\n"
            "Gunakan /batal untuk menghentikannya.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    # ── Mode 1: /buat (tanpa argumen) → cek preview state ──
    if not context.args:
        from handlers.preview_handler import get_preview_state, clear_preview_state
        state = get_preview_state(chat_id)

        if not state:
            await update.message.reply_text(
                "❓ *Cara pakai:*\n\n"
                "`/buat [judul buku]` — langsung buat\n"
                "`/preview [judul]` — preview dulu sebelum buat\n\n"
                "*Contoh langsung:*\n"
                "• `/buat 7 Hari Belajar Docker`\n"
                "• `/buat Belajar Python dari Nol`",
                parse_mode=ParseMode.MARKDOWN,
            )
            return

        # Ada preview state → konfirmasi & mulai dengan outline yang sudah disetujui
        title    = state["title"]
        outline  = state["outline"]
        notifier = TelegramNotifier(chat_id=chat_id)

        await update.message.reply_text(
            f"✅ *Konfirmasi diterima!*\n\n"
            f"📚 *{title}*\n"
            f"📖 {len(outline.get('chapters', []))} bab akan dibuat\n\n"
            f"🚀 Pipeline dimulai...",
            parse_mode=ParseMode.MARKDOWN,
        )

        clear_preview_state(chat_id)

        task = asyncio.create_task(
            _run(title=title, chat_id=chat_id, notifier=notifier, outline=outline)
        )
        _tasks[chat_id] = task
        return

    # ── Mode 2: /buat [judul] → langsung buat tanpa preview ──
    title    = " ".join(context.args)
    notifier = TelegramNotifier(chat_id=chat_id)

    await update.message.reply_text(
        f"🚀 *Memulai pembuatan buku...*\n\n"
        f"📚 *{title}*\n\n"
        f"Pipeline berjalan berurutan:\n"
        f"1️⃣ Outline Planner\n"
        f"2️⃣ Research Agent\n"
        f"3️⃣ Chapter Writer\n"
        f"4️⃣ Editor & Reviewer\n"
        f"5️⃣ Formatter\n\n"
        f"⏳ Estimasi: 5–15 menit\n"
        f"Kamu akan dapat update tiap tahap selesai.\n\n"
        f"💡 _Tips: Gunakan /preview [judul] untuk preview & revisi struktur dulu_",
        parse_mode=ParseMode.MARKDOWN,
    )

    task = asyncio.create_task(
        _run(title=title, chat_id=chat_id, notifier=notifier, outline=None)
    )
    _tasks[chat_id] = task


async def _run(title: str, chat_id: int, notifier: TelegramNotifier, outline: dict | None):
    """Jalankan pipeline. Jika outline sudah ada (dari preview), lewati step 1."""
    import traceback
    import logging

    logger = logging.getLogger(__name__)

    async def on_progress(step, total, label, detail=""):
        await notifier.send_progress(step, total, label, detail)

    try:
        result = await run_pipeline(
            title=title,
            on_progress=on_progress,
            chat_id=chat_id,
            existing_outline=outline,
        )
        await notifier.send_done(result)

    except asyncio.CancelledError:
        await notifier.send("🚫 *Proses dibatalkan.*")

    except Exception as e:
        # Ambil full traceback untuk logging di terminal
        tb = traceback.format_exc()
        logger.error(f"Pipeline error:\n{tb}")

        # Kirim pesan error yang informatif ke Telegram
        error_type = type(e).__name__
        error_msg  = str(e) or "(tidak ada pesan error)"

        # Potong jika terlalu panjang untuk Telegram
        detail = f"{error_type}: {error_msg}"
        if len(detail) > 500:
            detail = detail[:500] + "..."

        await notifier.send_error(detail)

    finally:
        _tasks.pop(chat_id, None)


@authorized_only
async def handle_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    # Batalkan task pipeline jika ada
    task = _tasks.get(chat_id)
    if task and not task.done():
        task.cancel()
        await update.message.reply_text("🚫 Proses sedang dibatalkan...")
        return

    # Batalkan preview state jika ada
    from handlers.preview_handler import get_preview_state, clear_preview_state
    if get_preview_state(chat_id):
        clear_preview_state(chat_id)
        await update.message.reply_text("🚫 Preview dibatalkan.")
        return

    await update.message.reply_text("ℹ️ Tidak ada proses yang sedang berjalan.")