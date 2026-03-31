"""History storage and priority helpers."""

from __future__ import annotations

import json
from pathlib import Path


DEFAULT_HISTORY = {"entries": {}, "sessions": []}


def load_history(path: str) -> dict:
    file_path = Path(path)
    if not file_path.exists():
        return DEFAULT_HISTORY.copy()

    raw = file_path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return DEFAULT_HISTORY.copy()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return DEFAULT_HISTORY.copy()
    if not isinstance(data, dict):
        return DEFAULT_HISTORY.copy()

    data.setdefault("entries", {})
    data.setdefault("sessions", [])
    return data


def save_history(path: str, data: dict) -> None:
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def record_attempt(history: dict, word_key: str, direction: str, status: str, user_answer: str, expected: str) -> None:
    entries = history.setdefault("entries", {})
    node = entries.setdefault(
        word_key,
        {
            "attempts": 0,
            "correct": 0,
            "partially_correct": 0,
            "wrong": 0,
            "last_status": "",
            "streak": 0,
        },
    )

    node["attempts"] += 1
    node[status] = node.get(status, 0) + 1
    node["last_status"] = status

    if status == "correct":
        node["streak"] = max(node.get("streak", 0), 0) + 1
    else:
        node["streak"] = 0

    history.setdefault("sessions", []).append(
        {
            "word": word_key,
            "direction": direction,
            "status": status,
            "user_answer": user_answer,
            "expected": expected,
        }
    )


def priority_score(history: dict, word_key: str) -> float:
    node = history.get("entries", {}).get(word_key)
    if not node:
        return 1.0

    attempts = max(node.get("attempts", 0), 1)
    wrong = node.get("wrong", 0)
    partial = node.get("partially_correct", 0)
    correct = node.get("correct", 0)
    streak = node.get("streak", 0)

    instability = 1.0 - (correct / attempts)
    score = 1.0 + wrong * 2.0 + partial * 1.0 + instability * 2.0 - min(streak, 3) * 0.5

    if node.get("last_status") in ("wrong", "partially_correct"):
        score += 1.0

    return max(score, 0.1)
