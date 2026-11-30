"""Tests for scripts/writing_stats.py. Run: python -m unittest discover tests"""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))

import writing_stats as ws  # noqa: E402


def run(text, *flags):
    args = ws.build_parser().parse_args([*flags, "unused.md"])
    return ws.analyze(text, args)


def sentence(n, word="word"):
    """A sentence of exactly n words."""
    return " ".join(["Start"] + [word] * (n - 1)) + "."


class SentenceSplitting(unittest.TestCase):
    def test_abbreviations_and_initials_do_not_split(self):
        text = "See e.g. the U.S. report by J. R. Smith. It has 3.5 pages."
        self.assertEqual(len(ws.split_sentences(text)), 2)

    def test_quotes_and_questions_split(self):
        self.assertEqual(len(ws.split_sentences('He said "stop." Then what? Nothing!')), 3)


class Exclusions(unittest.TestCase):
    def test_footnotes_quotes_code_and_tables_are_not_measured(self):
        text = "\n".join([
            "---", "title: Test", "---", "",
            "# Heading", "",
            "One body sentence here.", "",
            "> A quoted sentence that is long and should not count at all.", "",
            "```", "Code sentence. Another code sentence.", "```", "",
            "| a | b |", "|---|---|", "",
            "[^note]: " + sentence(108), "    Continued footnote text.", "",
        ])
        result = run(text)
        self.assertEqual(result["sentences"], 1)
        self.assertEqual(result["sentence_length"]["max"], 4)
        self.assertEqual(result["excluded"]["footnote_lines"], 2)
        self.assertEqual(result["excluded"]["quote_lines"], 1)

    def test_footnote_references_and_links_keep_prose(self):
        result = run("A [linked phrase](https://x.test) and a note.[^1] Done here.")
        self.assertEqual(result["sentences"], 2)
        self.assertEqual(result["sentence_length"]["min"], 2)


class LongParagraphs(unittest.TestCase):
    def test_flags_paragraph_over_limit_with_its_line(self):
        text = "Intro line one.\n\n" + " ".join(sentence(6 + i * 5) for i in range(6))
        prompts = run(text)["prompts"]["long_paragraphs"]
        self.assertEqual(len(prompts), 1)
        self.assertEqual(prompts[0]["line"], 3)
        self.assertEqual(prompts[0]["sentences"], 6)

    def test_limit_is_configurable_and_lists_are_ignored(self):
        text = " ".join(sentence(5 + i * 6) for i in range(5))
        self.assertEqual(run(text)["prompts"]["long_paragraphs"], [])
        self.assertEqual(len(run(text, "--max-paragraph-sentences", "4")["prompts"]["long_paragraphs"]), 1)
        listed = "\n".join("- " + sentence(5) + " " + sentence(9) + " " + sentence(14) for _ in range(3))
        self.assertEqual(run(listed)["prompts"]["long_paragraphs"], [])


class SimilarSentenceRuns(unittest.TestCase):
    def test_flags_even_run_across_adjacent_paragraphs(self):
        text = sentence(12) + " " + sentence(13) + "\n\n" + sentence(11) + " " + sentence(12) + " " + sentence(30)
        runs = run(text)["prompts"]["similar_sentence_runs"]
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["lengths"], [12, 13, 11, 12])
        self.assertEqual(runs[0]["line"], 1)

    def test_varied_rhythm_is_not_flagged(self):
        text = " ".join(sentence(n) for n in (5, 22, 9, 31, 12, 4, 18))
        self.assertEqual(run(text)["prompts"]["similar_sentence_runs"], [])

    def test_heading_breaks_a_run(self):
        text = sentence(10) + " " + sentence(10) + "\n\n## Next\n\n" + sentence(10) + " " + sentence(10)
        self.assertEqual(run(text)["prompts"]["similar_sentence_runs"], [])


class SimilarParagraphRuns(unittest.TestCase):
    def test_flags_run_of_same_size_paragraphs(self):
        same = sentence(10) + " " + sentence(20)
        text = "\n\n".join([same] * 4 + [sentence(5)])
        runs = run(text)["prompts"]["similar_paragraph_runs"]
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["paragraphs"], 4)
        self.assertEqual(runs[0]["words"], [30, 30, 30, 30])

    def test_varied_paragraph_sizes_are_not_flagged(self):
        text = "\n\n".join(sentence(n) for n in (10, 40, 15, 60, 8))
        self.assertEqual(run(text)["prompts"]["similar_paragraph_runs"], [])


class LexicalVariety(unittest.TestCase):
    def test_repetitive_text_scores_lower_than_varied_text(self):
        flat = " ".join(["The plan is good and the plan is fine."] * 20)
        varied = ("Ravens wheel above granite ridges while hikers trade stories about storms, "
                  "maps, broken boots and stubborn mules. Later, lanterns flicker beside "
                  "a cold river as someone hums an old sailor's tune. ") * 3
        self.assertLess(ws.mattr(flat.lower().split(), 50), 0.3)
        self.assertGreater(run(varied)["lexical_variety"]["mattr_50"], run(flat)["lexical_variety"]["mattr_50"])

    def test_short_text_uses_plain_ratio(self):
        self.assertEqual(ws.mattr(["a", "b", "a", "c"], 50), 0.75)


if __name__ == "__main__":
    unittest.main()
