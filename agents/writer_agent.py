"""
AGENT 3: Chapter Writer (Generic + Programming + Networking)
"""
import json
from agents.base_agent import BaseAgent
from config.settings import MODEL_WRITER, MAX_TOKENS_WRITER


SYSTEM_PROMPT = """Kamu adalah penulis buku teknis profesional dalam Bahasa Indonesia.
Kamu berpengalaman menulis buku pemrograman, jaringan komputer, DevOps, dan tutorial teknis.

GAYA PENULISAN UMUM:
- Ramah dan encouraging untuk pembaca
- Analogi sehari-hari untuk konsep yang rumit
- Contoh nyata, bukan toy example
- Markdown rapi dan konsisten
- Kata sapaan "kamu"

MODE PENULISAN — sesuaikan berdasarkan book_type:

### MODE: programming
- Setiap konsep WAJIB disertai kode yang bisa langsung dijalankan
- Format kode: code block dengan nama bahasa (```python, ```javascript, dll)
- Sertakan output yang diharapkan setelah setiap kode
- Jelaskan kode baris per baris untuk kode yang kompleks
- Tambahkan section "🧪 Coba Sendiri" dengan variasi latihan
- Tunjukkan error umum + cara debug-nya
- Gunakan struktur: Teori → Kode Dasar → Kode Lanjutan → Latihan

### MODE: networking
- Setiap konsep jaringan WAJIB disertai diagram ASCII topologi/flow
- Sertakan perintah CLI lengkap (ping, traceroute, netstat, tcpdump, wireshark, dll)
- Tunjukkan contoh packet / header secara tekstual jika relevan
- Gunakan format diagram ASCII yang jelas:
  ```
  [Client] --→ [Router] --→ [Switch] --→ [Server]
  192.168.1.x   10.0.0.1    10.0.0.2    10.0.0.10
  ```
- Tambahkan section "🔧 Lab Praktik" dengan skenario nyata
- Jelaskan alur paket data step by step

### MODE: devops
- Sertakan file konfigurasi lengkap (Dockerfile, docker-compose.yml, YAML K8s, dll)
- Tampilkan setiap command dengan output yang diharapkan
- Tunjukkan before/after konfigurasi
- Tambahkan troubleshooting umum

### MODE: database
- Sertakan query SQL/NoSQL lengkap dengan contoh data
- Tunjukkan schema/model data yang jelas
- Tampilkan output query

### MODE: lainnya
- Sertakan studi kasus dan contoh nyata
- Latihan refleksi / action item di akhir bab

PENTING: Tulis konten LENGKAP dalam Markdown. Minimal 1500 kata."""


USER_PROMPT = """Tulis konten lengkap untuk bab berikut.

JUDUL BUKU         : {book_title}
JENIS BUKU (MODE)  : {book_type}
BAHASA PEMROGRAMAN : {prog_lang}

=== OUTLINE BAB ===
{outline_json}

=== MATERI RISET ===
{research_json}

=== INSTRUKSI WAJIB ===
1. Pembuka menarik yang relevan dengan topik bab
2. Jelaskan setiap konsep dengan bahasa sederhana + analogi
3. Sertakan SEMUA code_examples dari materi riset dalam code block lengkap
4. Sertakan SEMUA network_diagrams dari materi riset sebagai diagram ASCII
5. Sertakan SEMUA commands dengan penjelasan dan contoh output
6. Tambahkan "💡 Tips" dan "⚠️ Perhatian" di tempat relevan
7. Section "🧪 Latihan / Lab Praktik" di akhir bab
8. "## Rangkuman Bab {day}" di akhir bab
9. Gunakan emoji relevan di setiap heading

FORMAT HEADING:
- `# Bab {day}: [Judul]`  → judul utama bab
- `## [Judul Section]`    → section utama
- `### [Judul Sub]`       → sub-section

FORMAT KODE:
```python       ← untuk Python
```javascript   ← untuk JavaScript
```bash         ← untuk command terminal
```sql          ← untuk query SQL
```yaml         ← untuk YAML/config
```dockerfile   ← untuk Dockerfile
```text         ← untuk output / diagram ASCII"""


async def run(chapter_outline: dict, research_data: dict,
              chapter_number: int, book_title: str = "",
              book_type: str = "umum") -> dict:

    agent     = BaseAgent(f"WriterAgent-Bab{chapter_number}", MODEL_WRITER, MAX_TOKENS_WRITER)
    prog_lang = "tidak ada"

    # Coba ambil dari outline jika ada
    if hasattr(chapter_outline, "get"):
        prog_lang = chapter_outline.get("programming_language") or "tidak ada"

    print(f"    🤖 Model: {MODEL_WRITER} | Mode: {book_type}")

    content = await agent.call_llm(
        SYSTEM_PROMPT,
        USER_PROMPT.format(
            book_title=book_title,
            book_type=book_type,
            prog_lang=prog_lang,
            outline_json=json.dumps(chapter_outline, ensure_ascii=False, indent=2),
            research_json=json.dumps(research_data,  ensure_ascii=False, indent=2),
            day=chapter_outline["day"],
        ),
    )

    return {
        "day":        chapter_outline["day"],
        "title":      chapter_outline["title"],
        "content":    content,
        "word_count": len(content.split()),
    }