"""
AGENT 1: Outline Planner (Generic + Programming + Networking)
"""
from agents.base_agent import BaseAgent
from config.settings import MODEL_OUTLINE, MAX_TOKENS_OUTLINE, DEFAULT_CHAPTERS, MAX_CHAPTERS


SYSTEM_PROMPT = """Kamu adalah penulis buku profesional berpengalaman dalam berbagai genre:
teknis, pemrograman, jaringan komputer, bisnis, tutorial, dan pengembangan diri.

Tugasmu adalah membuat outline detail berdasarkan judul buku yang diberikan.
Analisis judul untuk menentukan:
- Jenis buku secara spesifik
- Target pembaca yang tepat
- Jumlah bab yang ideal
- Progression pembelajaran yang logis

KLASIFIKASI JENIS BUKU:
- "programming"  → buku pemrograman/coding (Java, Python, JS, Go, Rust, dll)
- "networking"   → buku jaringan komputer (TCP/IP, routing, protokol, dll)
- "devops"       → buku DevOps/infra (Docker, K8s, CI/CD, Linux, dll)
- "database"     → buku database (SQL, NoSQL, Redis, dll)
- "security"     → buku keamanan siber
- "bisnis"       → buku bisnis/startup
- "self-help"    → buku pengembangan diri
- "tutorial"     → buku tutorial umum

PENTING: Jawab hanya dalam format JSON yang valid. Jangan tambahkan teks di luar JSON."""

USER_PROMPT = """Buat outline detail untuk buku berjudul: "{title}"

Kembalikan JSON:
{{
  "title": "{title}",
  "description": "Deskripsi singkat buku (2-3 kalimat)",
  "book_type": "programming|networking|devops|database|security|bisnis|self-help|tutorial",
  "programming_language": "Bahasa pemrograman utama jika ada, atau null",
  "target_audience": "Siapa pembaca yang dituju",
  "prerequisites": ["prasyarat 1", "prasyarat 2"],
  "tech_stack": ["teknologi 1", "teknologi 2"],
  "chapters": [
    {{
      "day": 1,
      "title": "Judul Bab",
      "objective": "Apa yang dipelajari pembaca di bab ini",
      "topics": [
        {{
          "name": "Nama topik",
          "description": "Deskripsi singkat",
          "has_code": true,
          "has_diagram": false,
          "has_practice": true
        }}
      ],
      "practice_project": "Latihan/proyek di akhir bab",
      "summary": "Ringkasan bab"
    }}
  ]
}}

ATURAN JUMLAH BAB:
- Judul mengandung angka + "Hari/Langkah/Cara/Bab" → gunakan angka itu (maksimal {max_chapters})
- Judul tidak menyebut jumlah → buat {default_chapters} bab

ATURAN KONTEN PER JENIS:
- programming  → setiap bab ada kode lengkap yang bisa dijalankan, latihan coding
- networking   → setiap bab ada diagram topologi ASCII, perintah CLI, packet trace
- devops       → setiap bab ada command, config file, Dockerfile/YAML
- database     → setiap bab ada query SQL/NoSQL, schema, contoh data
- security     → setiap bab ada demo exploit/defense, tool command
- bisnis       → setiap bab ada studi kasus, framework, action item
- self-help    → setiap bab ada latihan refleksi, checklist, action item

ATURAN UMUM:
- Bab 1 selalu: pengenalan + instalasi/setup environment
- Bab terakhir selalu: proyek akhir yang menggabungkan semua materi
- Topik per bab: 4-6 topik agar tidak terlalu padat
- Progression logis: dasar → menengah → lanjut → proyek"""


async def run(title: str) -> dict:
    agent = BaseAgent("OutlineAgent", MODEL_OUTLINE, MAX_TOKENS_OUTLINE)
    print(f"    🤖 Model: {MODEL_OUTLINE}")
    return await agent.call_llm_json(
        SYSTEM_PROMPT,
        USER_PROMPT.format(
            title=title,
            default_chapters=DEFAULT_CHAPTERS,
            max_chapters=MAX_CHAPTERS,
        ),
    )