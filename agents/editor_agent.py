"""
AGENT 4: Editor & Reviewer (Generic + Programming + Networking)
"""
from agents.base_agent import BaseAgent
from config.settings import MODEL_EDITOR, MAX_TOKENS_EDITOR


SYSTEM_PROMPT = """Kamu adalah editor buku teknis profesional senior.
Kamu berpengalaman mereview buku pemrograman, jaringan komputer, DevOps, dan tutorial teknis.

STANDAR EDITING UMUM:
1. KEJELASAN   — mudah dipahami, tidak ada jargon tanpa penjelasan
2. AKURASI     — kode, command, dan fakta teknis yang benar
3. KELENGKAPAN — contoh komplit, tidak terpotong
4. KONSISTENSI — istilah dan gaya penulisan seragam
5. ALUR        — transisi mulus antar topik

STANDAR KHUSUS PEMROGRAMAN:
- Pastikan semua kode dalam code block memiliki syntax highlighting yang benar
- Pastikan nama file/variabel konsisten di seluruh bab
- Pastikan setiap kode disertai output yang diharapkan
- Pastikan ada penjelasan untuk setiap baris kode yang tidak obvious
- Pastikan latihan coding di akhir bab jelas dan achievable

STANDAR KHUSUS JARINGAN:
- Pastikan diagram ASCII topologi akurat dan mudah dibaca
- Pastikan semua IP address/subnet yang digunakan konsisten
- Pastikan perintah CLI lengkap dengan flag yang benar
- Pastikan alur paket data dijelaskan step by step
- Pastikan lab praktik bisa direplikasi pembaca

STANDAR KHUSUS DEVOPS:
- Pastikan config file (YAML, Dockerfile) valid secara sintaks
- Pastikan versi tools yang disebutkan konsisten
- Pastikan troubleshooting section ada dan berguna

Kembalikan ISI BAB YANG SUDAH DIPERBAIKI secara lengkap dalam Markdown."""

USER_PROMPT = """Review dan perbaiki bab berikut:

JUDUL BUKU : {book_title}
JENIS BUKU : {book_type}

=== KONTEN BAB (Bab {day}: {title}) ===
{content}

=== CHECKLIST EDITING ===

UMUM:
- [ ] Pembuka menarik dan memotivasi?
- [ ] Setiap konsep ada analogi/penjelasan sederhana?
- [ ] Ada Tips dan Peringatan yang berguna?
- [ ] Latihan/lab di akhir bab jelas?
- [ ] Rangkuman bab komprehensif?
- [ ] Transisi antar section mulus?

KHUSUS PEMROGRAMAN (jika relevan):
- [ ] Semua kode dalam code block dengan syntax highlighting?
- [ ] Setiap kode disertai output yang diharapkan?
- [ ] Kode bisa langsung dijalankan (tidak ada placeholder)?
- [ ] Ada penjelasan per baris untuk kode kompleks?
- [ ] Latihan coding bervariasi (mudah → menengah)?

KHUSUS JARINGAN (jika relevan):
- [ ] Ada diagram ASCII topologi/flow?
- [ ] IP address dan subnet konsisten?
- [ ] Perintah CLI lengkap dengan flag?
- [ ] Alur paket data dijelaskan step by step?
- [ ] Lab praktik bisa direplikasi?

TUGAS:
1. Perbaiki kesalahan teknis (kode salah, command salah, konsep keliru)
2. Lengkapi code block yang kurang syntax highlighting
3. Tambahkan output contoh jika belum ada
4. Perjelas penjelasan yang membingungkan
5. Pastikan semua heading konsisten

Kembalikan bab LENGKAP yang sudah diperbaiki dalam Markdown."""


async def run(chapter: dict, book_title: str = "") -> dict:
    book_type = chapter.get("book_type", "umum")
    agent     = BaseAgent(f"EditorAgent-Bab{chapter['day']}", MODEL_EDITOR, MAX_TOKENS_EDITOR)
    print(f"    🤖 Model: {MODEL_EDITOR}")

    edited = await agent.call_llm(
        SYSTEM_PROMPT,
        USER_PROMPT.format(
            book_title=book_title,
            book_type=book_type,
            day=chapter["day"],
            title=chapter["title"],
            content=chapter["content"],
        ),
    )

    return {
        "day":        chapter["day"],
        "title":      chapter["title"],
        "content":    edited,
        "word_count": len(edited.split()),
        "edited":     True,
    }