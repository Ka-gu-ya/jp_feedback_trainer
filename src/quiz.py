"""CLI quiz app for Japanese vocabulary practice."""

from __future__ import annotations

import argparse
import random
import sys

from src.parser import VocabEntry, load_notes_file
from src.scoring import STATUS_CORRECT, STATUS_PARTIALLY_CORRECT, score_answer
from src.storage import load_history, priority_score, record_attempt, save_history


def _safe_text(value: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    return value.encode(encoding, errors="replace").decode(encoding, errors="replace")


def _p(value: str = "") -> None:
    print(_safe_text(value))


def _configure_stdio_utf8() -> None:
    # Keep stdin/stdout in UTF-8 so Chinese/Japanese answers are preserved in history.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except (OSError, ValueError):
                pass


def build_prompt(entry: VocabEntry, mode: str) -> tuple[str, str, list[str]]:
    if mode == "jp2zh":
        prompt = f"日语 -> 中文\n单词: {entry.japanese_word}\n读音: {entry.reading or '(未知)'}\n词性: {entry.part_of_speech or '(未知)'}"
        expected = entry.chinese_meaning
        alternatives = []
        return prompt, expected, alternatives

    prompt = f"中文 -> 日语\n中文释义: {entry.chinese_meaning}\n词性: {entry.part_of_speech or '(未知)'}"
    expected = entry.japanese_word
    alternatives = []
    return prompt, expected, alternatives


def weighted_sample(entries: list[VocabEntry], history: dict, count: int) -> list[VocabEntry]:
    weighted = []
    for entry in entries:
        score = priority_score(history, entry.japanese_word)
        weighted.append((score, entry))

    # High score => appears more often in candidate pool, prioritizing mistakes/unstable words.
    pool: list[VocabEntry] = []
    for score, entry in weighted:
        repeats = max(1, int(round(score)))
        pool.extend([entry] * repeats)

    if not pool:
        return []

    chosen: list[VocabEntry] = []
    used = set()
    while pool and len(chosen) < min(count, len(entries)):
        item = random.choice(pool)
        key = item.note_id
        if key not in used:
            chosen.append(item)
            used.add(key)
        pool = [x for x in pool if x.note_id not in used]

    return chosen


def run_quiz(notes_path: str, history_path: str, mode: str, count: int) -> None:
    entries = load_notes_file(notes_path)
    if not entries:
        _p("未解析到词条，请检查 data/选中的笔记.txt 格式。")
        return

    history = load_history(history_path)
    questions = weighted_sample(entries, history, count)

    _p(f"已加载 {len(entries)} 个词条，本轮 {len(questions)} 题，模式: {mode}")
    _p("输入 :q 可提前结束。\n")

    correct = 0
    partial = 0

    for idx, entry in enumerate(questions, start=1):
        prompt, expected, alternatives = build_prompt(entry, mode)
        _p(f"[{idx}/{len(questions)}]")
        _p(prompt)
        if entry.example_sentence:
            _p(f"例句: {entry.example_sentence}")

        user_input = input("你的答案: ").strip()
        if user_input == ":q":
            break

        status = score_answer(user_input, expected, alternatives)
        record_attempt(history, entry.japanese_word, mode, status, user_input, expected)

        if status == STATUS_CORRECT:
            correct += 1
            _p("结果: correct")
        elif status == STATUS_PARTIALLY_CORRECT:
            partial += 1
            _p("结果: partially_correct")
        else:
            _p("结果: wrong")

        _p(f"参考答案: {expected}")
        if entry.related_or_antonym:
            _p(f"关联/反义: {entry.related_or_antonym}")
        _p()

    save_history(history_path, history)
    total = len(history.get("sessions", []))
    _p("测验结束。")
    _p(f"本轮统计 -> correct: {correct}, partially_correct: {partial}, wrong: {max(len(questions) - correct - partial, 0)}")
    _p(f"历史记录已保存: {history_path} (累计作答条目: {total})")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Japanese feedback trainer CLI")
    parser.add_argument("--notes", default="data/选中的笔记.txt", help="Anki导出的tab分隔txt路径")
    parser.add_argument("--history", default="records/history.json", help="答题历史JSON路径")
    parser.add_argument("--mode", choices=["jp2zh", "zh2jp"], default="jp2zh", help="出题方向")
    parser.add_argument("--count", type=int, default=10, help="本轮题目数量")
    return parser


def main() -> None:
    _configure_stdio_utf8()
    args = build_parser().parse_args()
    run_quiz(args.notes, args.history, args.mode, args.count)


if __name__ == "__main__":
    main()
