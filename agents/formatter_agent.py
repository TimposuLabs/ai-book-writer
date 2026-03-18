"""
AGENT 5: Formatter (Generic)
Menyusun semua bab menjadi:
  - output/[slug].md   → file Markdown (selalu dibuat)
  - output/[slug].pdf  → file PDF via pandoc (jika tersedia)
"""
import re
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from config.settings import OUTPUT_DIR


def _slug(title: str) -> str:
    s = title.lower()
    s = re.sub(r'[^\w\s-]', '', s)
    s = re.sub(r'[\s_]+', '-', s)
    return s.strip('-') or "buku"


def _cover(title: str, author: str) -> str:
    now = datetime.now()
    return f"""# {title}

---

**Penulis:** {author}
**Dibuat dengan:** Multi-Agent AI (via OpenRouter)
**Tanggal:** {now.strftime("%B %Y")}
**Versi:** 1.0.0

---

> *"Perjalanan seribu mil dimulai dari satu langkah."*

---

"""


def _preface(title: str) -> str:
    return f"""## 📝 Kata Pengantar

Selamat datang di **"{title}"**!

Buku ini dirancang untuk membawa kamu dari pemula hingga mahir secara
terstruktur — satu bab dalam satu waktu. Setiap bab dibangun di atas
bab sebelumnya sehingga progression belajarmu terasa alami.

### Cara Menggunakan Buku Ini

1. **Ikuti urutan babnya** — setiap bab dibangun di atas bab sebelumnya
2. **Praktikkan setiap contoh** — jangan hanya dibaca
3. **Kerjakan latihan di akhir bab** — cara terbaik memahami materi
4. **Jangan takut salah** — kesalahan adalah bagian dari belajar

Selamat belajar! 🚀

---

"""


def _toc(chapters: list) -> str:
    toc = "## 📋 Daftar Isi\n\n"
    for ch in chapters:
        toc += f"- [Bab {ch['day']}: {ch['title']}](#bab-{ch['day']})\n"
    return toc


def _closing(title: str) -> str:
    return f"""## 🎉 Selamat!

Kamu telah menyelesaikan **"{title}"**!

Teruslah berlatih dan terapkan apa yang sudah kamu pelajari
dalam proyek nyata. Jangan berhenti di sini — ini baru permulaan! 🚀

---
*Dibuat secara otomatis menggunakan Multi-Agent AI*
"""


def convert_to_pdf(md_path: Path) -> Path | None:
    """
    Konversi file .md ke .pdf menggunakan pandoc.
    Mengembalikan Path ke file PDF, atau None jika pandoc tidak tersedia.
    """
    pdf_path = md_path.with_suffix(".pdf")

    # Cek apakah pandoc tersedia
    if not shutil.which("pandoc"):
        print("    ⚠️  pandoc tidak ditemukan, PDF tidak dibuat.")
        print("       Install: https://pandoc.org/installing.html")
        return None

    try:
        result = subprocess.run(
            [
                "pandoc",
                str(md_path),
                "-o", str(pdf_path),
                "--pdf-engine=xelatex",
                "-V", "geometry:margin=2.5cm",
                "-V", "fontsize=12pt",
                "-V", "linestretch=1.5",
                "--highlight-style=tango",   # syntax highlighting kode
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )

        if result.returncode == 0 and pdf_path.exists():
            size_kb = pdf_path.stat().st_size / 1024
            print(f"    ✅ PDF: {pdf_path} ({size_kb:.1f} KB)")
            return pdf_path
        else:
            # xelatex tidak ada, coba tanpa engine khusus
            result2 = subprocess.run(
                ["pandoc", str(md_path), "-o", str(pdf_path)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result2.returncode == 0 and pdf_path.exists():
                size_kb = pdf_path.stat().st_size / 1024
                print(f"    ✅ PDF: {pdf_path} ({size_kb:.1f} KB)")
                return pdf_path
            else:
                print(f"    ⚠️  Gagal buat PDF: {result2.stderr[:200]}")
                return None

    except subprocess.TimeoutExpired:
        print("    ⚠️  Timeout saat membuat PDF")
        return None
    except Exception as e:
        print(f"    ⚠️  Error PDF: {e}")
        return None


async def run(title: str, author: str, chapters: list) -> dict:
    print(f"    📝 Menyusun {len(chapters)} bab menjadi satu buku...")

    # ── Susun konten Markdown ─────────────────────────────
    parts = [
        _cover(title, author),
        _preface(title),
        _toc(chapters),
        "\n---\n\n",
    ]

    total_words = 0
    for ch in sorted(chapters, key=lambda x: x["day"]):
        parts.append(f'<a id="bab-{ch["day"]}"></a>\n\n')
        parts.append(ch["content"])
        parts.append("\n\n---\n\n")
        total_words += ch.get("word_count", 0)

    parts.append(_closing(title))

    full_book = "\n".join(parts)

    # ── Simpan file .md ───────────────────────────────────
    slug        = _slug(title)
    md_path     = Path(OUTPUT_DIR) / f"{slug}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(full_book)

    md_size_kb = md_path.stat().st_size / 1024
    print(f"    ✅ MD : {md_path} ({md_size_kb:.1f} KB)")
    print(f"    📊 Total kata: {total_words:,}")

    # ── Konversi ke PDF ───────────────────────────────────
    print(f"    🔄 Mengkonversi ke PDF...")
    pdf_path = convert_to_pdf(md_path)

    return {
        "md_path":        str(md_path),
        "md_filename":    f"{slug}.md",
        "pdf_path":       str(pdf_path) if pdf_path else None,
        "pdf_filename":   f"{slug}.pdf" if pdf_path else None,
        "pdf_available":  pdf_path is not None,
        "total_words":    total_words,
        "total_chapters": len(chapters),
        "file_size_kb":   md_size_kb,
        # output_path tetap ada untuk backward compatibility
        "output_path":    str(md_path),
        "filename":       f"{slug}.md",
    }