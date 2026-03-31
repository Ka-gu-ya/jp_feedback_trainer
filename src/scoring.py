"""Flexible scoring for quiz answers."""

from __future__ import annotations

import re
import unicodedata

STATUS_CORRECT = "correct"
STATUS_PARTIALLY_CORRECT = "partially_correct"
STATUS_WRONG = "wrong"


def _katakana_to_hiragana(text: str) -> str:
    chars: list[str] = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:
            chars.append(chr(code - 0x60))
        else:
            chars.append(ch)
    return "".join(chars)


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).lower().strip()
    normalized = _katakana_to_hiragana(normalized)
    normalized = re.sub(r"[\s\u3000]+", "", normalized)
    normalized = re.sub(r"[、。！？!?.,;；:：\-_/()（）\[\]{}'\"“”‘’]", "", normalized)
    return normalized


def split_candidates(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"[；;、,，/｜|]", text) if p.strip()]


def score_answer(user_answer: str, expected_answer: str, alternatives: list[str] | None = None) -> str:
    """Return one of: correct, partially_correct, wrong."""
    alternatives = alternatives or []

    user_norm = normalize_text(user_answer)
    if not user_norm:
        return STATUS_WRONG

    candidates = [expected_answer, *alternatives]
    expanded: list[str] = []
    for candidate in candidates:
        expanded.extend(split_candidates(candidate) or [candidate])

    normalized_candidates = [normalize_text(c) for c in expanded if normalize_text(c)]

    if user_norm in normalized_candidates:
        return STATUS_CORRECT

    for cand in normalized_candidates:
        if len(user_norm) >= 2 and len(cand) >= 2 and (user_norm in cand or cand in user_norm):
            ratio = min(len(user_norm), len(cand)) / max(len(user_norm), len(cand))
            if ratio >= 0.75:
                return STATUS_PARTIALLY_CORRECT

    for cand in normalized_candidates:
        overlap = len(set(user_norm) & set(cand))
        denom = max(len(set(cand)), 1)
        if overlap / denom >= 0.6:
            return STATUS_PARTIALLY_CORRECT

    return STATUS_WRONG
