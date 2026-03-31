import unittest

from src.scoring import STATUS_CORRECT, STATUS_PARTIALLY_CORRECT, STATUS_WRONG, score_answer


class ScoringTests(unittest.TestCase):
    def test_score_correct_exact_match(self) -> None:
        self.assertEqual(score_answer("ありがとう", "ありがとう"), STATUS_CORRECT)

    def test_score_partially_correct_by_substring(self) -> None:
        self.assertEqual(score_answer("非常", "非常好"), STATUS_PARTIALLY_CORRECT)

    def test_score_wrong_for_unrelated_answer(self) -> None:
        self.assertEqual(score_answer("猫", "犬"), STATUS_WRONG)

    def test_score_correct_using_alternatives(self) -> None:
        self.assertEqual(score_answer("みる", "見る", ["みる"]), STATUS_CORRECT)


if __name__ == "__main__":
    unittest.main()
