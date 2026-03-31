import unittest

from src.parser import parse_anki_tsv


class ParserTests(unittest.TestCase):
    def test_parse_anki_tsv_extracts_required_fields(self) -> None:
        text = (
            "id-1\t食べる\t動詞\tたべる\t吃；进食\t\t\t\t毎日ご飯を食べる。\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t\t反義: 断食\n"
        )

        items = parse_anki_tsv(text)

        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(item.japanese_word, "食べる")
        self.assertEqual(item.reading, "たべる")
        self.assertIn("動詞", item.part_of_speech)
        self.assertIn("吃", item.chinese_meaning)
        self.assertIn("食べる", item.example_sentence)
        self.assertIn("反義", item.related_or_antonym)


if __name__ == "__main__":
    unittest.main()
