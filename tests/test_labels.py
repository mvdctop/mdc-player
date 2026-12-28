import unittest

from mdc_player.labels import LABELS, get_labels


class LabelTests(unittest.TestCase):
    def test_supported_languages_have_all_keys(self):
        for language in ("zh-Hans", "zh-Hant", "en", "ja", "ko", "es"):
            labels = get_labels(language)
            self.assertEqual(set(labels), set(LABELS))
            if language != "en":
                self.assertNotEqual(labels["play"], LABELS["play"])

    def test_unknown_language_falls_back_to_english(self):
        self.assertEqual(get_labels("fr")["play"], LABELS["play"])

    def test_language_aliases_are_normalised(self):
        self.assertEqual(get_labels("zh_CN")["close"], get_labels("zh-Hans")["close"])
        self.assertEqual(get_labels("ZH-tw")["close"], get_labels("zh-Hant")["close"])
