"""Regression tests for the December 2026 lexicon refresh.

The headlines come from the 2026-12-19 and 2026-12-26 digests, where the
older lexicon missed the company, the model or the topic.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from entities import extract_entities
from models import Category, NewsItem
from tagger import tag_item


class LexiconRefreshTests(unittest.TestCase):
    def test_new_companies(self):
        found = extract_entities("SoftBank, Cohere, Tencent and Perplexity had a busy week")
        self.assertEqual(set(found.companies), {"SoftBank", "Cohere", "Tencent", "Perplexity"})

    def test_new_models_credit_their_makers(self):
        found = extract_entities("GLM-5.4, Hy4.1, Gemini Helium, Muse Glimmer 1.5 and GPT-6.2 Astra")
        self.assertEqual(set(found.models), {"GLM-5.4", "Hy4.1", "Gemini Helium", "Muse Glimmer 1.5", "GPT-6.2 Astra"})
        self.assertEqual(set(found.companies), {"Zhipu AI", "Tencent", "Google", "Meta", "OpenAI"})

    def test_lookalike_words_do_not_match(self):
        found = extract_entities("A coherent, inherently rhythmic and perplexing plan")
        self.assertEqual(found.companies + found.models, [])

    def test_data_centre_spelling(self):
        item = NewsItem("New York extends its data centre pause", "Projects wait through 2027.")
        self.assertIs(tag_item(item), Category.CHIPS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
