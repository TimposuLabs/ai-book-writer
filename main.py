"""
main.py — CLI entry point
Jalankan:
  python main.py
  python main.py "7 Hari Belajar Docker"
  python main.py "10 Langkah Menjadi Data Scientist"
  python main.py "Panduan Lengkap Kubernetes"
"""
import sys
import os

# Pastikan Python mencari module dari folder project ini
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
from pipeline import run

GREEN  = "\033[92m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RED    = "\033[91m"
BOLD   = "\033[1m"
RESET  = "\033[0m"


def get_title() -> str:
    if len(sys.argv) > 1:
        return " ".join(sys.argv[1:])
    print(f"{BOLD}{CYAN}")
    print("╔══════════════════════════════════════════════════════╗")
    print("║          📚 AI Book Writer — Generic                 ║")
    print("╚══════════════════════════════════════════════════════╝")
    print(f"{RESET}")
    print(f"{CYAN}Contoh judul:{RESET}")
    print("  • 7 Hari Belajar Docker")
    print("  • 10 Langkah Menjadi Data Scientist")
    print("  • Panduan Lengkap Python untuk Pemula")
    print("  • Cara Membangun Startup dari Nol")
    print()
    title = input(f"{BOLD}Masukkan judul buku: {RESET}").strip()
    return title or "7 Hari Belajar Docker"


def _progress_bar(current: int, total: int, length: int = 10) -> str:
    filled = int(length * current / total)
    return "█" * filled + "░" * (length - filled)


async def on_progress(step: int, total: int, label: str, detail: str = ""):
    bar = _progress_bar(step, total)
    pct = int(100 * step / total)
    print(f"\n{BOLD}{YELLOW}[{bar}] {pct}% — STEP {step}/{total}: {label}{RESET}")
    if detail:
        print(f"{CYAN}ℹ️  {detail}{RESET}")


async def main():
    title = get_title()

    print(f"""
{BOLD}{CYAN}╔══════════════════════════════════════════════════════╗
║  📚 AI Book Writer                                    ║
║  Judul : {title[:44]:<44}  ║
╚══════════════════════════════════════════════════════╝{RESET}
""")

    try:
        result = await run(title=title, on_progress=on_progress)

        print(f"""
{BOLD}{GREEN}╔══════════════════════════════════════════════════════╗
║  🎉 BUKU SELESAI!                                     ║
╠══════════════════════════════════════════════════════╣
║  📄 {result['filename']:<49}║
║  📝 Kata  : {result['total_words']:,}{' '*(42-len(f"{result['total_words']:,}"))  }║
║  📖 Bab   : {result['total_chapters']}{' '*(43-len(str(result['total_chapters'])))  }║
║  ⏱️  Waktu : {result['elapsed']:.0f} detik{' '*(39-len(f"{result['elapsed']:.0f} detik"))  }║
╚══════════════════════════════════════════════════════╝{RESET}
""")

    except Exception as e:
        print(f"{RED}❌ Error: {e}{RESET}")
        raise


if __name__ == "__main__":
    asyncio.run(main())