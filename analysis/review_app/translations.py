"""Saved English review aids for exact messages in the pinned HW3 collection.

No network or language detection runs in the review app. The catalog was
curated from the observed non-English messages; English originals have no
entry. Hash matching prevents a translation from attaching to changed text.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path


@lru_cache(maxsize=1)
def _catalog() -> dict:
    document = json.loads(Path(__file__).with_suffix(".json").read_text())
    items = document["items"]
    for digest, item in items.items():
        if hashlib.sha256(item["source_text"].encode()).hexdigest() != digest:
            raise ValueError("Translation catalog contains a mismatched source fingerprint")
        if item["source_language"] == "en" or not item["english"].strip():
            raise ValueError("Review translations require non-English source text and an English rendering")
    return items


def translation_for_text(text: str) -> dict | None:
    item = _catalog().get(hashlib.sha256(text.encode()).hexdigest())
    if item is None or item["source_text"] != text:
        return None
    return {key: item[key] for key in ("source_language", "source_language_name", "english")}


def translations_for_trace(trace: dict) -> dict:
    result = {}
    for idx, message in enumerate(trace["trace"]):
        if message.get("role") not in ("user", "assistant"):
            continue
        text = message.get("text")
        if isinstance(text, str) and (translation := translation_for_text(text)) is not None:
            result[str(idx)] = translation
    return result
