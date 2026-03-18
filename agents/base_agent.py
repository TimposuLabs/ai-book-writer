"""
Base Agent — parent class semua agen
"""
import asyncio
import json
import httpx
from config.settings import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    OPENROUTER_HEADERS,
    TEMPERATURE,
)


class BaseAgent:
    def __init__(self, name: str, model: str, max_tokens: int):
        self.name        = name
        self.model       = model
        self.max_tokens  = max_tokens
        self.retry_count = 5    # dinaikkan dari 3 → 5
        self.retry_delay = 10   # dinaikkan dari 5 → 10 detik base

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            **OPENROUTER_HEADERS,
        }

    async def call_llm(self, system_prompt: str, user_prompt: str,
                       temperature: float = TEMPERATURE) -> str:
        payload = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
        }

        # Timeout lebih besar — editor bab 12 bisa 4-5 menit response time
        timeout = httpx.Timeout(
            connect=20.0,    # koneksi awal
            read=360.0,      # baca response (6 menit)
            write=30.0,      # kirim request
            pool=20.0,       # tunggu koneksi dari pool
        )

        for attempt in range(1, self.retry_count + 1):
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    r = await client.post(
                        f"{OPENROUTER_BASE_URL}/chat/completions",
                        headers=self._headers(),
                        json=payload,
                    )
                    r.raise_for_status()
                    return r.json()["choices"][0]["message"]["content"].strip()

            except httpx.ReadError as e:
                # ReadError = koneksi drop saat baca response
                # Jeda lebih lama sebelum retry
                print(f"    ⚠️  [{self.name}] ReadError (koneksi terputus): {e}")
                if attempt < self.retry_count:
                    wait = self.retry_delay * attempt  # 10s, 20s, 30s, 40s
                    print(f"    🔄 Retry {attempt}/{self.retry_count} dalam {wait}s...")
                    await asyncio.sleep(wait)
                else:
                    raise

            except (
                httpx.HTTPStatusError,
                httpx.TimeoutException,
                httpx.ConnectError,
                httpx.RemoteProtocolError,
                httpx.NetworkError,
            ) as e:
                err_type = type(e).__name__
                err_msg  = str(e) or "no message"
                print(f"    ⚠️  [{self.name}] {err_type}: {err_msg}")
                if attempt < self.retry_count:
                    wait = self.retry_delay * attempt
                    print(f"    🔄 Retry {attempt}/{self.retry_count} dalam {wait}s...")
                    await asyncio.sleep(wait)
                else:
                    raise

    async def call_llm_json(self, system_prompt: str, user_prompt: str) -> dict:
        """
        Panggil LLM dan parse hasilnya sebagai JSON.
        Lebih robust: retry jika JSON tidak valid, ekstrak JSON dari teks panjang.
        """
        for attempt in range(1, self.retry_count + 1):
            raw = await self.call_llm(system_prompt, user_prompt, temperature=0.3)
            cleaned = self._extract_json(raw)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError as e:
                print(f"    ⚠️  [{self.name}] JSON parse error (attempt {attempt}): {e}")
                print(f"    📄 Raw (200 char): {cleaned[:200]}")
                if attempt < self.retry_count:
                    print(f"    🔄 Retry parse dalam {self.retry_delay}s...")
                    await asyncio.sleep(self.retry_delay)
                else:
                    raise ValueError(
                        f"[{self.name}] Gagal parse JSON setelah {self.retry_count} percobaan.\n"
                        f"Error: {e}\nRaw: {cleaned[:300]}"
                    )

    @staticmethod
    def _extract_json(raw: str) -> str:
        """
        Bersihkan response dari model agar menjadi JSON yang valid.
        Menangani berbagai format: code fence, teks sebelum/sesudah JSON, dll.
        """
        raw = raw.strip()

        # 1. Hapus code fence ```json ... ``` atau ``` ... ```
        import re
        # Coba ekstrak dari dalam code fence dulu
        fence_match = re.search(r'```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```', raw, re.DOTALL)
        if fence_match:
            return fence_match.group(1).strip()

        # 2. Hapus prefix code fence jika ada
        for fence in ["```json", "```"]:
            if raw.startswith(fence):
                raw = raw[len(fence):]
                break

        # 3. Hapus suffix code fence jika ada
        if raw.endswith("```"):
            raw = raw[:-3]

        raw = raw.strip()

        # 4. Cari blok JSON paling luar { ... } atau [ ... ]
        # Berguna jika model menambahkan teks penjelasan sebelum/sesudah JSON
        start_brace = raw.find('{')
        start_bracket = raw.find('[')

        # Tentukan posisi awal JSON
        if start_brace == -1 and start_bracket == -1:
            return raw  # Tidak ada JSON, kembalikan apa adanya

        if start_brace == -1:
            start = start_bracket
            open_c, close_c = '[', ']'
        elif start_bracket == -1:
            start = start_brace
            open_c, close_c = '{', '}'
        else:
            # Ambil yang lebih dulu muncul
            if start_brace < start_bracket:
                start = start_brace
                open_c, close_c = '{', '}'
            else:
                start = start_bracket
                open_c, close_c = '[', ']'

        # 5. Temukan penutup yang sesuai dengan menghitung kedalaman
        depth = 0
        in_string = False
        escape_next = False
        end = start

        for i, ch in enumerate(raw[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_string:
                escape_next = True
                continue
            if ch == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == open_c:
                depth += 1
            elif ch == close_c:
                depth -= 1
                if depth == 0:
                    end = i
                    break

        return raw[start:end + 1].strip()