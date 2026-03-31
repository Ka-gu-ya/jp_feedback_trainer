"""Parser for Anki-exported tab-separated notes."""

from __future__ import annotations

import csv
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class VocabEntry:
    """One vocabulary entry parsed from Anki TSV."""

    note_id: str
    japanese_word: str
    reading: str
    part_of_speech: str
    chinese_meaning: str
    example_sentence: str
    related_or_antonym: str

    def to_dict(self) -> dict:
        return asdict(self)


def _read_text_with_fallbacks(path: Path) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "cp932", "shift_jis"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _is_likely_pos(value: str) -> bool:
    if not value:
        return False
    hints = ("名", "动", "形", "副", "詞", "词", "verb", "noun", "adj", "adv")
    lowered = value.lower()
    return any(h in value for h in hints) or any(h in lowered for h in ("verb", "noun", "adj", "adv"))


def _contains_han(value: str) -> bool:
    return any("\u4e00" <= ch <= "\u9fff" for ch in value)


def _is_mostly_kana(value: str) -> bool:
    stripped = re.sub(r"\s+", "", value)
    if not stripped:
        return False
    kana = sum(1 for ch in stripped if ("\u3040" <= ch <= "\u30ff") or ch == "ー")
    return kana / len(stripped) >= 0.7


def _find_reading(fields: list[str]) -> str:
    kana_pattern = re.compile(r"[ぁ-ゖァ-ヺー]{2,}")
    for field in fields:
        matched = kana_pattern.search(field)
        if matched:
            return _clean(matched.group(0))
    return ""


def _find_first_meaning(fields: list[str], skip: set[int]) -> str:
    # Prefer Han-heavy strings (typically Chinese meanings) and avoid POS/reading-like values.
    candidates: list[str] = []
    for idx, field in enumerate(fields):
        if idx in skip:
            continue
        val = _clean(field)
        if len(val) >= 2:
            candidates.append(val)

    preferred = [
        c
        for c in candidates
        if _contains_han(c) and not _is_likely_pos(c) and not _is_mostly_kana(c)
    ]
    if preferred:
        return preferred[0]

    fallback = [c for c in candidates if not _is_likely_pos(c) and not _is_mostly_kana(c)]
    if fallback:
        return fallback[0]

    if candidates:
        return candidates[0]
    return ""


def _find_example(fields: list[str], seed: str) -> str:
    candidates = [_clean(f) for f in fields if _clean(f)]
    if not candidates:
        return ""
    candidates = [c for c in candidates if c != seed]
    if not candidates:
        return ""
    sentence_like = [c for c in candidates if any(p in c for p in ("。", "？", "！", "?", "!", "，", ",", " "))]
    if sentence_like:
        return max(sentence_like, key=len)
    return max(candidates, key=len)


def _find_related_or_antonym(fields: list[str], chosen: set[str]) -> str:
    hints = ("反", "同", "近", "类", "關聯", "关联", "antonym", "synonym")
    for field in fields:
        val = _clean(field)
        if not val or val in chosen:
            continue
        lowered = val.lower()
        if any(h in val for h in hints) or any(h in lowered for h in ("antonym", "synonym")):
            return val
    return ""


def parse_anki_tsv(text: str) -> list[VocabEntry]:
    """Parse Anki tab-separated export text into vocab entries."""
    rows = csv.reader(text.splitlines(), delimiter="\t")
    entries: list[VocabEntry] = []
    for row in rows:
        fields = [_clean(col) for col in row]
        if len(fields) < 2:
            continue

        note_id = fields[0]
        japanese_word = fields[1]
        if not japanese_word:
            continue

        reading = _find_reading(fields[2:15])

        part_of_speech = ""
        for col in fields[2:8]:
            if _is_likely_pos(col):
                part_of_speech = _clean(col)
                break

        chinese_meaning = _find_first_meaning(fields[2:12], skip={0, 1})
        example_sentence = _find_example(fields[8:24], seed=chinese_meaning)
        related_or_antonym = _find_related_or_antonym(fields, {chinese_meaning, example_sentence})

        entries.append(
            VocabEntry(
                note_id=note_id,
                japanese_word=japanese_word,
                reading=reading,
                part_of_speech=part_of_speech,
                chinese_meaning=chinese_meaning,
                example_sentence=example_sentence,
                related_or_antonym=related_or_antonym,
            )
        )
    return entries


def load_notes_file(path: str) -> list[VocabEntry]:
    text = _read_text_with_fallbacks(Path(path))
    return parse_anki_tsv(text)
