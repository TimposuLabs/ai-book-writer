"""
handlers/preview_handler.py

Alur:
  1. /preview [judul]    → generate outline → tampilkan ke user
  2. /revisi [instruksi] → revisi outline berdasarkan instruksi user
  3. /buat               → konfirmasi & mulai pipeline dengan outline yang sudah disetujui
  4. /batal              → batalkan preview
"""
import json
from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
from handlers.auth import authorized_only
from agents import outline_agent
from config.settings import MODEL_OUTLINE, MAX_TOKENS_OUTLINE

# Simpan state preview per user: {chat_id: {"title": ..., "outline": ...}}
_preview_state: dict[int, dict] = {}

MODEL_REVISI     = MODEL_OUTLINE
MAX_TOKENS_REVISI = 4000


# ──────────────────────────────────────────────────────
# HELPER: Sederhanakan outline sebelum dikirim ke model
# Mengurangi ukuran JSON agar tidak melebihi max_tokens
# ──────────────────────────────────────────────────────

def _simplify_outline(outline: dict) -> dict:
    """
    Buat versi ringkas outline — hapus field verbose yang tidak perlu.
    Tujuan: kurangi ukuran JSON yang dikirim ke model saat revisi.
    """
    simplified = {
        "title":                outline.get("title", ""),
        "book_type":            outline.get("book_type", ""),
        "programming_language": outline.get("programming_language"),
        "target_audience":      outline.get("target_audience", ""),
        "prerequisites":        outline.get("prerequisites", []),
        "tech_stack":           outline.get("tech_stack", []),
        "chapters":             [],
    }
    for ch in outline.get("chapters", []):
        simplified["chapters"].append({
            "day":              ch.get("day"),
            "title":            ch.get("title", ""),
            "objective":        ch.get("objective", ""),
            "topics": [
                {
                    "name":         t.get("name", ""),
                    "has_code":     t.get("has_code", False),
                    "has_practice": t.get("has_practice", False),
                }
                for t in ch.get("topics", [])
            ],
            "practice_project": ch.get("practice_project", ""),
        })
    return simplified


def _merge_outline(old: dict, new: dict) -> dict:
    """
    Merge outline baru dengan outline lama.
    Pertahankan field penting jika model tidak mengembalikannya.
    """
    for key in ["title", "book_type", "programming_language",
                "target_audience", "prerequisites", "tech_stack",
                "description"]:
        if key not in new or not new.get(key):
            new[key] = old.get(key)
    if not new.get("chapters"):
        new["chapters"] = old.get("chapters", [])
    return new


# ──────────────────────────────────────────────────────
# FORMAT TAMPILAN OUTLINE
# ──────────────────────────────────────────────────────

def _format_outline(outline: dict) -> str:
    """Format outline menjadi teks rapi untuk Telegram."""
    title      = outline.get("title", "")
    book_type  = outline.get("book_type", "umum")
    prog_lang  = outline.get("programming_language") or ""
    audience   = outline.get("target_audience", "")
    prereqs    = outline.get("prerequisites", [])
    tech_stack = outline.get("tech_stack", [])
    chapters   = outline.get("chapters", [])

    jenis = f"{book_type}" + (f" ({prog_lang})" if prog_lang else "")

    lines = [
        f"📋 *Preview: \"{title}\"*\n",
        f"🎯 *Jenis*    : {jenis}",
        f"👤 *Target*   : {audience}",
    ]
    if prereqs:
        lines.append(f"📌 *Prasyarat*: {', '.join(prereqs)}")
    if tech_stack:
        lines.append(f"🔧 *Tech stack*: {', '.join(tech_stack)}")

    lines.append("\n─────────────────────────────")

    for ch in chapters:
        lines.append(f"\n📖 *Bab {ch['day']}: {ch['title']}*")
        lines.append(f"   _{ch.get('objective', '')}_")
        for t in ch.get("topics", []):
            icon = "💻" if t.get("has_code") else "📝"
            lines.append(f"   {icon} {t['name']}")
        if ch.get("practice_project"):
            lines.append(f"   🧪 _Latihan: {ch['practice_project']}_")

    lines.append("\n─────────────────────────────")
    lines.append(
        "\n✏️ *Ingin merevisi?*\n"
        "Ketik `/revisi [instruksi]`\n"
        "_Contoh:_\n"
        "`/revisi tambahkan topik exception handling di bab 4`\n"
        "`/revisi hapus bab 6 dan gabungkan ke bab 5`\n"
        "`/revisi tambah 1 bab tentang unit testing`\n\n"
        "✅ *Setuju & mulai buat buku?*\n"
        "Ketik `/buat` _(tanpa judul)_ untuk konfirmasi\n\n"
        "❌ *Batalkan?* Ketik `/batal`"
    )
    return "\n".join(lines)


def _format_outline_revised(outline: dict) -> str:
    """Format outline revisi — ringkas, fokus perubahan."""
    chapters = outline.get("chapters", [])
    lines    = ["✏️ *Outline telah direvisi!*\n\n📋 *Struktur terbaru:*\n"]
    for ch in chapters:
        lines.append(f"📖 *Bab {ch['day']}: {ch['title']}*")
        for t in ch.get("topics", []):
            icon = "💻" if t.get("has_code") else "📝"
            lines.append(f"   {icon} {t['name']}")
    lines.append(
        "\n─────────────────────────────\n"
        "✏️ Revisi lagi? `/revisi [instruksi]`\n"
        "✅ Setuju? `/buat`\n"
        "❌ Batalkan? `/batal`"
    )
    return "\n".join(lines)


# ──────────────────────────────────────────────────────
# PROMPTS REVISI
# ──────────────────────────────────────────────────────

SYSTEM_REVISI = """Kamu adalah editor outline buku profesional.
Tugasmu: terima outline JSON + instruksi revisi, kembalikan outline yang sudah direvisi.

ATURAN MUTLAK — WAJIB DIIKUTI:
1. Output HANYA berupa JSON mentah yang valid
2. DILARANG menulis teks apapun sebelum atau sesudah JSON
3. DILARANG menggunakan code fence (``` atau ```json)
4. DILARANG menulis komentar, penjelasan, atau catatan
5. Karakter pertama output HARUS { dan karakter terakhir HARUS }
6. Pastikan semua tanda kurung { } [ ] tertutup dengan benar
7. Jangan potong output di tengah — tulis JSON sampai SELESAI"""

USER_REVISI = """OUTLINE SAAT INI:
{outline_json}

INSTRUKSI REVISI:
{instruksi}

Terapkan revisi. Kembalikan outline lengkap dalam format JSON yang sama.
INGAT: mulai dengan {{ dan akhiri dengan }} — tidak ada teks lain."""


# ──────────────────────────────────────────────────────
# HANDLER: /preview [judul]
# ──────────────────────────────────────────────────────

@authorized_only
async def handle_preview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    if not context.args:
        await update.message.reply_text(
            "❓ *Cara pakai:*\n\n"
            "`/preview [judul buku]`\n\n"
            "*Contoh:*\n"
            "• `/preview Belajar Pemrograman Java Dasar`\n"
            "• `/preview Panduan Jaringan Komputer`\n"
            "• `/preview 7 Hari Belajar Docker`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    title = " ".join(context.args)

    msg = await update.message.reply_text(
        f"🔍 *Membuat preview untuk:*\n_{title}_\n\n"
        f"⏳ Sedang generate struktur buku...",
        parse_mode=ParseMode.MARKDOWN,
    )

    try:
        outline = await outline_agent.run(title)
        _preview_state[chat_id] = {"title": title, "outline": outline}

        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=msg.message_id,
            text=_format_outline(outline),
            parse_mode=ParseMode.MARKDOWN,
        )

    except Exception as e:
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=msg.message_id,
            text=f"❌ *Gagal generate preview:*\n\n`{e}`",
            parse_mode=ParseMode.MARKDOWN,
        )


# ──────────────────────────────────────────────────────
# HANDLER: /revisi [instruksi]
# ──────────────────────────────────────────────────────

@authorized_only
async def handle_revisi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    state   = _preview_state.get(chat_id)

    if not state:
        await update.message.reply_text(
            "⚠️ Tidak ada preview aktif.\n"
            "Gunakan `/preview [judul]` terlebih dahulu.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    if not context.args:
        await update.message.reply_text(
            "❓ *Cara pakai:*\n\n"
            "`/revisi [instruksi perubahan]`\n\n"
            "*Contoh:*\n"
            "• `/revisi tambahkan topik exception handling di bab 4`\n"
            "• `/revisi hapus bab 6, gabungkan ke bab 5`\n"
            "• `/revisi ubah bab 7 jadi studi kasus aplikasi e-commerce`\n"
            "• `/revisi tambah 1 bab tentang unit testing`",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    instruksi = " ".join(context.args)

    msg = await update.message.reply_text(
        f"✏️ *Merevisi outline...*\n\n_{instruksi}_",
        parse_mode=ParseMode.MARKDOWN,
    )

    try:
        from agents.base_agent import BaseAgent

        agent = BaseAgent(
            name="RevisiAgent",
            model=MODEL_REVISI,
            max_tokens=MAX_TOKENS_REVISI,
        )

        # Kirim versi ringkas agar tidak melebihi token
        outline_ringkas = _simplify_outline(state["outline"])
        outline_json    = json.dumps(outline_ringkas, ensure_ascii=False, indent=2)

        print(f"    📏 Ukuran outline JSON: {len(outline_json)} karakter")

        revised = await agent.call_llm_json(
            system_prompt=SYSTEM_REVISI,
            user_prompt=USER_REVISI.format(
                outline_json=outline_json,
                instruksi=instruksi,
            ),
        )

        # Merge agar field penting tidak hilang
        revised = _merge_outline(state["outline"], revised)

        # Update state
        _preview_state[chat_id]["outline"] = revised

        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=msg.message_id,
            text=_format_outline_revised(revised),
            parse_mode=ParseMode.MARKDOWN,
        )

    except Exception as e:
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=msg.message_id,
            text=f"❌ *Gagal merevisi:*\n\n`{str(e)[:300]}`\n\nCoba ulangi dengan instruksi yang lebih sederhana.",
            parse_mode=ParseMode.MARKDOWN,
        )


# ──────────────────────────────────────────────────────
# FUNGSI: ambil & hapus state preview
# ──────────────────────────────────────────────────────

def get_preview_state(chat_id: int) -> dict | None:
    return _preview_state.get(chat_id)


def clear_preview_state(chat_id: int):
    _preview_state.pop(chat_id, None)