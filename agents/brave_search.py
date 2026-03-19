"""
agents/brave_search.py
Client untuk Brave Search API — digunakan oleh researcher_agent
untuk mencari referensi terkini dari internet sebelum menulis materi bab.

Docs: https://api.search.brave.com/app/documentation/web-search
"""
import httpx
from config.settings import BRAVE_API_KEY

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"


async def search(query: str, count: int = 5) -> list[dict]:
    """
    Cari referensi dari internet menggunakan Brave Search API.

    Args:
        query : query pencarian
        count : jumlah hasil (max 20)

    Returns:
        list of {title, url, description}
        Kosong jika API key tidak ada atau error.
    """
    if not BRAVE_API_KEY:
        return []

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(
                BRAVE_SEARCH_URL,
                headers={
                    "Accept": "application/json",
                    "Accept-Encoding": "gzip",
                    "X-Subscription-Token": BRAVE_API_KEY,
                },
                params={
                    "q":          query,
                    "count":      count,
                    "safesearch": "moderate",
                },
            )
            r.raise_for_status()
            data    = r.json()
            results = data.get("web", {}).get("results", [])

            return [
                {
                    "title":       item.get("title", ""),
                    "url":         item.get("url", ""),
                    "description": item.get("description", ""),
                }
                for item in results
            ]

    except Exception as e:
        print(f"    ⚠️  Brave Search error: {e}")
        return []


def format_search_results(results: list[dict]) -> str:
    """Format hasil pencarian menjadi teks untuk dimasukkan ke prompt."""
    if not results:
        return ""

    lines = ["=== REFERENSI INTERNET TERKINI ==="]
    for i, r in enumerate(results, 1):
        lines.append(f"\n[{i}] {r['title']}")
        lines.append(f"    URL: {r['url']}")
        if r["description"]:
            lines.append(f"    {r['description']}")

    lines.append("\n===================================")
    return "\n".join(lines)


async def search_for_chapter(
    book_title: str,
    chapter_title: str,
    topics: str,
    book_type: str,
) -> str:
    """
    Cari referensi untuk satu bab buku.
    Membuat query yang relevan berdasarkan konteks bab.
    Returns: string referensi yang siap dimasukkan ke prompt.
    """
    if not BRAVE_API_KEY:
        return ""

    # Buat query yang spesifik
    query = f"{chapter_title} {book_type} tutorial Indonesia"
    if book_type in ("programming", "devops", "database", "networking"):
        query = f"{chapter_title} contoh kode {book_type} terbaru"

    print(f"    🔍 Brave Search: {query[:60]}...")
    results = await search(query, count=5)

    if not results:
        return ""

    return format_search_results(results)