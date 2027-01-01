import json
import unittest
from pathlib import Path


class LabelTests(unittest.TestCase):
    def test_supported_languages_have_all_keys(self):
        module = (Path(__file__).parents[1] / "src/mdc_player/frontend/mdc-player.js").read_text("utf8")
        labels, _ = json.JSONDecoder().raw_decode(module.split("const translations = ")[1])
        self.assertEqual(len(labels), 6)
        for language, values in labels.items():
            self.assertEqual(values.keys(), labels["en"].keys(), language)
