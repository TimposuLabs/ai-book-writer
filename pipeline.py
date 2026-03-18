"""
pipeline.py — Logic pipeline utama (CLI & Telegram)
"""
import asyncio
import json
import re
import time
from pathlib import Path
from agents import outline_agent, researcher_agent, writer_agent, editor_agent, formatter_agent
from config.settings import OUTPUT_DIR, OPENROUTER_API_KEY, CHAPTER_SLEEP_SEC


def _slug(title: str) -> str:
    s = title.lower()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s_]+', '-', s)
    return s.strip('-') or "buku"


def _ckpt_dir(title: str, chat_id: int | None = None) -> Path:
    base = Path(OUTPUT_DIR)
    p    = base / (f"chat_{chat_id}/" if chat_id else "") / _slug(title)
    p    = Path(str(p))
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_ckpt(title: str, stage: str, data, chat_id=None):
    path = _ckpt_dir(title, chat_id) / f"ckpt_{stage}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_ckpt(title: str, stage: str, chat_id=None):
    path = _ckpt_dir(title, chat_id) / f"ckpt_{stage}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


async def run(title: str, on_progress=None, chat_id=None, existing_outline=None) -> dict:
    """
    Jalankan pipeline lengkap.

    Args:
        title            : Judul buku
        on_progress      : async callback(step, total, label, detail)
        chat_id          : ID chat Telegram (opsional)
        existing_outline : Outline dari /preview jika sudah ada (skip step 1)
    """
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY tidak ditemukan di .env")

    async def progress(step, label, detail=""):
        if on_progress:
            await on_progress(step, 5, label, detail)

    start = time.time()

    # ── STEP 1: OUTLINE ──────────────────────────────────────
    await progress(1, "Outline Planner", f'Membuat struktur "{title}"...')
    outline = load_ckpt(title, "outline", chat_id)
    if not outline:
        if existing_outline:
            # Gunakan outline dari /preview yang sudah disetujui user
            outline = existing_outline
            print(f"    ✅ Menggunakan outline dari preview ({len(outline.get('chapters', []))} bab)")
        else:
            outline = await outline_agent.run(title)
        save_ckpt(title, "outline", outline, chat_id)

    book_type  = outline.get("book_type", "umum")
    prog_lang  = outline.get("programming_language") or "tidak ada"
    tech_stack = outline.get("tech_stack", [])

    print(f"    📌 Jenis buku: {book_type}")
    if prog_lang != "tidak ada":
        print(f"    💻 Bahasa    : {prog_lang}")
    if tech_stack:
        print(f"    🔧 Tech stack: {', '.join(tech_stack)}")

    # ── STEP 2: RESEARCH ─────────────────────────────────────
    await progress(2, "Research Agent", "Mengumpulkan materi tiap bab...")
    research = load_ckpt(title, "research", chat_id)
    if not research:
        research = await researcher_agent.run(outline)
        save_ckpt(title, "research", research, chat_id)

    # ── STEP 3: WRITER ───────────────────────────────────────
    await progress(3, "Chapter Writer", "Mulai menulis bab...")
    chapters = load_ckpt(title, "chapters", chat_id)
    if not chapters:
        chapters  = []
        total_ch  = len(outline["chapters"])
        for i, ch_outline in enumerate(outline["chapters"]):
            # Cek checkpoint per bab agar tidak ulang dari awal jika error
            ch_ckpt = load_ckpt(title, f"chapter_{ch_outline['day']}", chat_id)
            if ch_ckpt:
                chapters.append(ch_ckpt)
                print(f"    📂 Bab {ch_outline['day']} dimuat dari checkpoint")
                continue

            await progress(3, "Chapter Writer",
                           f"Menulis Bab {i+1}/{total_ch}: {ch_outline['title']}...")
            ch = await writer_agent.run(
                chapter_outline=ch_outline,
                research_data=research["chapters"][i],
                chapter_number=i + 1,
                book_title=title,
                book_type=book_type,
            )
            chapters.append(ch)
            # Simpan checkpoint per bab
            save_ckpt(title, f"chapter_{ch_outline['day']}", ch, chat_id)
            print(f"    ✅ Bab {i+1} selesai ({ch['word_count']:,} kata)")
            if i < total_ch - 1:
                await asyncio.sleep(CHAPTER_SLEEP_SEC)
        save_ckpt(title, "chapters", chapters, chat_id)

    # ── STEP 4: EDITOR ───────────────────────────────────────
    await progress(4, "Editor & Reviewer", "Mereview semua bab...")
    edited = load_ckpt(title, "edited", chat_id)
    if not edited:
        edited = []
        for i, ch in enumerate(chapters):
            # Cek checkpoint per bab editor
            ed_ckpt = load_ckpt(title, f"edited_{ch['day']}", chat_id)
            if ed_ckpt:
                edited.append(ed_ckpt)
                print(f"    📂 Edit Bab {ch['day']} dimuat dari checkpoint")
                continue

            ch["book_type"] = book_type
            await progress(4, "Editor",
                           f"Editing Bab {i+1}/{len(chapters)}: {ch['title']}...")
            ed = await editor_agent.run(ch, book_title=title)
            edited.append(ed)
            # Simpan checkpoint per bab
            save_ckpt(title, f"edited_{ch['day']}", ed, chat_id)
            print(f"    ✅ Edit Bab {i+1} selesai ({ed['word_count']:,} kata)")
            if i < len(chapters) - 1:
                await asyncio.sleep(CHAPTER_SLEEP_SEC)
        save_ckpt(title, "edited", edited, chat_id)

    # ── STEP 5: FORMATTER ────────────────────────────────────
    await progress(5, "Formatter", "Menyusun buku final...")
    result = await formatter_agent.run(
        title=title,
        author="AI Book Writer",
        chapters=edited,
    )

    result["title"]   = title
    result["elapsed"] = time.time() - start
    return result