"""
AGENT 2: Research Agent (Generic + Programming + Networking)
Menggunakan Brave Search API untuk referensi terkini dari internet.
"""
import asyncio
from agents.base_agent import BaseAgent
from agents.brave_search import search_for_chapter
from config.settings import MODEL_RESEARCH, MAX_TOKENS_RESEARCH, BRAVE_API_KEY


SYSTEM_PROMPT = """Kamu adalah peneliti dan pakar konten senior dengan keahlian mendalam di:
- Pemrograman: Python, JavaScript, Go, Rust, Java, C/C++, dan bahasa lainnya
- Jaringan Komputer: TCP/IP, OSI model, routing, switching, protokol, keamanan jaringan
- DevOps: Docker, Kubernetes, CI/CD, Linux, cloud
- Database: SQL, NoSQL, Redis, PostgreSQL, MongoDB
- Keamanan Siber: penetration testing, defense, kriptografi

Tugasmu adalah menyediakan materi AKURAT dan KOMPREHENSIF untuk setiap bab.
Jika tersedia referensi internet terkini, gunakan sebagai bahan tambahan untuk
memastikan informasi yang kamu berikan up-to-date.

STANDAR KUALITAS:
- Semua kode harus bisa dijalankan (tidak ada placeholder)
- Semua command harus lengkap dengan flag dan argumen
- Semua konsep jaringan dilengkapi diagram ASCII
- Semua contoh menggunakan kasus nyata, bukan toy example

PENTING: Jawab hanya dalam format JSON yang valid."""

USER_PROMPT = """Siapkan materi untuk bab berikut:

JUDUL BUKU         : {book_title}
JENIS BUKU         : {book_type}
BAHASA PEMROGRAMAN : {prog_lang}
BAB                : Bab {day} - {title}
OBJECTIVE          : {objective}
TOPIK              : {topics}

{search_context}

Kembalikan JSON:
{{
  "day": {day},
  "title": "{title}",
  "key_concepts": [
    {{
      "concept": "Nama konsep",
      "explanation": "Penjelasan detail 3-5 kalimat",
      "analogy": "Analogi sederhana"
    }}
  ],
  "code_examples": [
    {{
      "filename": "nama_file.py",
      "language": "python",
      "description": "Apa yang dilakukan kode ini",
      "code": "# kode lengkap yang bisa dijalankan\nprint('Hello')",
      "output": "Output yang diharapkan saat dijalankan",
      "explanation": "Penjelasan baris per baris"
    }}
  ],
  "network_diagrams": [
    {{
      "title": "Judul diagram",
      "ascii_diagram": "Diagram topologi/flow dalam ASCII art",
      "explanation": "Penjelasan diagram"
    }}
  ],
  "commands": [
    {{
      "command": "perintah --lengkap --dengan flag",
      "description": "Apa yang dilakukan",
      "example_output": "Contoh output"
    }}
  ],
  "common_mistakes": [
    "Kesalahan umum 1 beserta cara memperbaikinya",
    "Kesalahan umum 2"
  ],
  "tips": ["Tips 1", "Tips 2"],
  "real_world_use_case": "Contoh penggunaan nyata di industri"
}}

ATURAN PENTING:
- Untuk book_type "programming" : isi code_examples dengan kode LENGKAP & RUNNABLE
- Untuk book_type "networking"  : isi network_diagrams dengan ASCII art topologi/flow
- Untuk book_type "devops"      : isi commands dan code_examples (Dockerfile, YAML, dll)
- Untuk book_type lain          : code_examples dan network_diagrams boleh kosong []"""


async def run(outline: dict) -> dict:
    agent      = BaseAgent("ResearchAgent", MODEL_RESEARCH, MAX_TOKENS_RESEARCH)
    book_title = outline.get("title", "")
    book_type  = outline.get("book_type", "umum")
    prog_lang  = outline.get("programming_language") or "tidak ada"

    # Info apakah Brave Search aktif
    if BRAVE_API_KEY:
        print(f"    🤖 Model: {MODEL_RESEARCH} + Brave Search")
    else:
        print(f"    🤖 Model: {MODEL_RESEARCH} (tanpa Brave Search)")
        print(f"       Tips: tambahkan BRAVE_API_KEY di .env untuk riset dari internet")

    results  = []
    chapters = outline["chapters"]

    for ch in chapters:
        topics_str = ", ".join(t["name"] for t in ch.get("topics", []))
        print(f"    📚 Researching: Bab {ch['day']} - {ch['title']}")

        # Cari referensi dari internet jika Brave API tersedia
        search_context = ""
        if BRAVE_API_KEY:
            search_context = await search_for_chapter(
                book_title=book_title,
                chapter_title=ch["title"],
                topics=topics_str,
                book_type=book_type,
            )

        result = await agent.call_llm_json(
            SYSTEM_PROMPT,
            USER_PROMPT.format(
                book_title=book_title,
                book_type=book_type,
                prog_lang=prog_lang,
                day=ch["day"],
                title=ch["title"],
                objective=ch.get("objective", ""),
                topics=topics_str,
                search_context=search_context,
            ),
        )
        results.append(result)

        if ch["day"] < len(chapters):
            await asyncio.sleep(1)

    return {"chapters": results}