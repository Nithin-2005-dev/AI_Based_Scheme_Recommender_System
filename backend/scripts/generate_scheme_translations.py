"""
One-time script to generate accurate Telugu (te) and Hindi (hi) translations
for all 300 schemes in govscheme.db and store them in backend/data/scheme_translations_{lang}.json.
Does NOT modify govscheme.db.
"""

import asyncio
import json
import os
import sqlite3
import sys
from pathlib import Path

import httpx

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "govscheme.db"
DATA_DIR = BASE_DIR / "data"
FIELDS = [
    "scheme_name",
    "details",
    "benefits",
    "eligibility",
    "application_process",
    "documents_required",
]

MAX_CHUNK = 1800


def chunk_text(text: str, max_len: int = MAX_CHUNK) -> list[str]:
    """Split long text on newline or sentence boundaries without breaking meaning."""
    text = text.strip()
    if len(text) <= max_len:
        return [text]

    chunks: list[str] = []
    current = ""
    # Prefer splitting by newlines first, then sentences
    paragraphs = text.split("\n")
    for para in paragraphs:
        candidate = f"{current}\n{para}" if current else para
        if len(candidate) <= max_len:
            current = candidate
        else:
            if current:
                chunks.append(current)
                current = ""
            if len(para) <= max_len:
                current = para
            else:
                # Split long paragraph by sentence
                sentences = para.replace(". ", ".\n").split("\n")
                for sent in sentences:
                    sent_cand = f"{current} {sent}".strip() if current else sent
                    if len(sent_cand) <= max_len:
                        current = sent_cand
                    else:
                        if current:
                            chunks.append(current)
                        if len(sent) <= max_len:
                            current = sent
                        else:
                            # Hard split fallback
                            for i in range(0, len(sent), max_len):
                                chunks.append(sent[i : i + max_len])
                            current = ""
    if current:
        chunks.append(current)
    return chunks


async def translate_chunk(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    text: str,
    target_lang: str,
) -> str:
    if not text or not text.strip():
        return text or ""

    url = "https://translate.googleapis.com/translate_a/single"
    for attempt in range(4):
        try:
            async with sem:
                resp = await client.get(
                    url,
                    params={
                        "client": "gtx",
                        "sl": "en",
                        "tl": target_lang,
                        "dt": "t",
                        "q": text,
                    },
                    timeout=20.0,
                )
            if resp.status_code == 429:
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            resp.raise_for_status()
            data = resp.json()
            if data and isinstance(data, list) and data[0]:
                return "".join(seg[0] for seg in data[0] if seg and seg[0])
        except Exception:
            await asyncio.sleep(0.8 * (attempt + 1))
    return text


async def translate_text(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    text: str,
    target_lang: str,
    cache: dict[str, str],
) -> str:
    if not text or not text.strip():
        return ""
    if text in cache:
        return cache[text]
    chunks = chunk_text(text)
    translated_chunks = []
    for ch in chunks:
        if ch in cache:
            translated_chunks.append(cache[ch])
        else:
            tr = await translate_chunk(client, sem, ch, target_lang)
            cache[ch] = tr
            translated_chunks.append(tr)
    result = "\n".join(translated_chunks) if len(chunks) > 1 else translated_chunks[0]
    cache[text] = result
    return result


async def translate_language(rows: list[tuple], target_lang: str):
    out_path = DATA_DIR / f"scheme_translations_{target_lang}.json"
    existing: dict[str, dict[str, str]] = {}
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    sem = asyncio.Semaphore(6)
    cache: dict[str, str] = {}
    limits = httpx.Limits(max_connections=10, max_keepalive_connections=5)

    async with httpx.AsyncClient(limits=limits) as client:
        async def process_row(row):
            slug = row[0]
            if slug in existing and all(k in existing[slug] for k in FIELDS):
                return slug, existing[slug]
            entry = {}
            tasks = [
                translate_text(client, sem, row[idx + 1] or "", target_lang, cache)
                for idx in range(len(FIELDS))
            ]
            results = await asyncio.gather(*tasks)
            for field, val in zip(FIELDS, results):
                entry[field] = val
            return slug, entry

        # Process in batches of 30 and checkpoint to disk
        batch_size = 30
        for start in range(0, len(rows), batch_size):
            batch = rows[start : start + batch_size]
            results = await asyncio.gather(*(process_row(r) for r in batch))
            for slug, entry in results:
                existing[slug] = entry
            out_path.write_text(
                json.dumps(existing, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"[{target_lang}] Saved {min(start + batch_size, len(rows))}/{len(rows)} schemes", flush=True)


async def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        f"SELECT slug, {', '.join(FIELDS)} FROM schemes ORDER BY id"
    ).fetchall()
    conn.close()
    print(f"Loaded {len(rows)} schemes from {DB_PATH}")

    langs = sys.argv[1:] if len(sys.argv) > 1 else ["te", "hi"]
    for lang in langs:
        await translate_language(rows, lang)


if __name__ == "__main__":
    asyncio.run(main())
