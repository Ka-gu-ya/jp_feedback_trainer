import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.parser import VocabEntry
from src.quiz import build_prompt, run_quiz
from src.storage import load_history, save_history


class QuizHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.entry = VocabEntry(
            note_id="n1",
            japanese_word="甘い",
            reading="あまい",
            part_of_speech="形容词",
            chinese_meaning="甜的；宽松的",
            example_sentence="このケーキは甘い。",
            related_or_antonym="反义：辛い",
        )

    def test_build_prompt_mapping_by_direction(self) -> None:
        _, expected_jp2zh, _ = build_prompt(self.entry, "jp2zh")
        _, expected_zh2jp, _ = build_prompt(self.entry, "zh2jp")

        self.assertEqual(expected_jp2zh, "甜的；宽松的")
        self.assertEqual(expected_zh2jp, "甘い")

    def test_run_quiz_records_expected_by_direction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            history_path = Path(tmp) / "history.json"
            save_history(str(history_path), {"entries": {}, "sessions": []})

            with patch("src.quiz.load_notes_file", return_value=[self.entry]), patch(
                "src.quiz.weighted_sample", return_value=[self.entry]
            ), patch("builtins.input", return_value="甜的"):
                run_quiz("ignored.txt", str(history_path), "jp2zh", 1)

            history = load_history(str(history_path))
            self.assertEqual(history["sessions"][-1]["direction"], "jp2zh")
            self.assertEqual(history["sessions"][-1]["expected"], "甜的；宽松的")
            self.assertEqual(history["sessions"][-1]["user_answer"], "甜的")

            with patch("src.quiz.load_notes_file", return_value=[self.entry]), patch(
                "src.quiz.weighted_sample", return_value=[self.entry]
            ), patch("builtins.input", return_value="甘い"):
                run_quiz("ignored.txt", str(history_path), "zh2jp", 1)

            history = load_history(str(history_path))
            self.assertEqual(history["sessions"][-1]["direction"], "zh2jp")
            self.assertEqual(history["sessions"][-1]["expected"], "甘い")
            self.assertEqual(history["sessions"][-1]["user_answer"], "甘い")

    def test_history_json_persists_cjk_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            history_path = Path(tmp) / "history.json"
            payload = {
                "entries": {},
                "sessions": [
                    {
                        "word": "甘い",
                        "direction": "jp2zh",
                        "status": "correct",
                        "user_answer": "甜的",
                        "expected": "甜的；宽松的",
                    }
                ],
            }
            save_history(str(history_path), payload)

            raw = history_path.read_text(encoding="utf-8")
            self.assertIn("甘い", raw)
            self.assertIn("甜的；宽松的", raw)

            loaded = json.loads(raw)
            self.assertEqual(loaded["sessions"][0]["user_answer"], "甜的")
            self.assertEqual(loaded["sessions"][0]["expected"], "甜的；宽松的")


if __name__ == "__main__":
    unittest.main()
