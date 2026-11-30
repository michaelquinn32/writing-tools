"""Tests for scripts/writing_stats.py. Run: python3 -m unittest discover -s tests"""

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))

import writing_stats as ws  # noqa: E402


def run(text, *flags):
    args = ws.build_parser().parse_args([*flags, "unused.md"])
    return ws.analyze(text, args)


def sentence(n, word="word"):
    """A simple sentence of exactly n words."""
    return " ".join(["Start"] + [word] * (n - 1)) + "."


def sent(text):
    return ws.Sentence(text, ws._WORD.findall(text), 1, 0)


class SentenceSplitting(unittest.TestCase):
    def test_abbreviations_and_initials_do_not_split(self):
        text = "See e.g. the U.S. report by J. R. Smith. It has 3.5 pages."
        self.assertEqual(len(ws.split_sentences(text)), 2)

    def test_quotes_and_questions_split(self):
        self.assertEqual(len(ws.split_sentences('He said "stop." Then what? Nothing!')), 3)


class Exclusions(unittest.TestCase):
    def test_footnotes_quotes_code_tables_and_fences_are_not_measured(self):
        text = "\n".join([
            "---", "title: Test", "---", "",
            "# Heading", "",
            "One body sentence here.", "",
            "> A quoted sentence that is long and should not count at all.", "",
            "```", "Code sentence. Another code sentence.", "```", "",
            "| a | b |", "|---|---|", "",
            '::: {.callout-note title="Lesson"}', "Callout sentence counts.", ":::", "",
            "[^note]: " + sentence(108), "    Continued footnote text.", "",
        ])
        result = run(text)
        self.assertEqual(result["sentences"], 2)
        self.assertEqual(result["sentence_length"]["max"], 4)
        self.assertEqual(result["excluded"]["footnote_lines"], 2)
        self.assertEqual(result["excluded"]["quote_lines"], 1)


class Dispersion(unittest.TestCase):
    def test_flat_rhythm_is_flagged_with_its_line(self):
        flat = " ".join(sentence(n) for n in (14, 15, 13, 14, 16, 14, 15, 13))
        prompts = run("Intro.\n\n" + flat)["prompts"]["flat_sentence_rhythm"]
        self.assertEqual(len(prompts), 1)
        self.assertEqual(prompts[0]["line"], 3)

    def test_wide_rhythm_is_not_flagged(self):
        lively = " ".join(sentence(n) for n in (6, 31, 12, 4, 24, 9, 40, 15, 7, 22))
        self.assertEqual(run(lively)["prompts"]["flat_sentence_rhythm"], [])

    def test_long_paragraph_alone_is_not_a_prompt(self):
        long_paragraph = " ".join(sentence(n) for n in (5, 30, 9, 41, 12, 3, 26, 8, 19, 35))
        result = run(long_paragraph)
        self.assertNotIn("long_paragraphs", result["prompts"])
        self.assertEqual(result["prompts"]["flat_sentence_rhythm"], [])

    def test_same_size_paragraphs_are_flagged_and_varied_are_not(self):
        same = sentence(10) + " " + sentence(20)
        flat = "\n\n".join([same] * 5)
        self.assertEqual(len(run(flat)["prompts"]["flat_paragraph_sizes"]), 1)
        varied = "\n\n".join(sentence(n) for n in (10, 60, 15, 90, 8))
        self.assertEqual(run(varied)["prompts"]["flat_paragraph_sizes"], [])

    def test_heading_breaks_a_rhythm_window(self):
        half = " ".join(sentence(14) for _ in range(4))
        self.assertEqual(run(half + "\n\n## Next\n\n" + half)["prompts"]["flat_sentence_rhythm"], [])


class Structure(unittest.TestCase):
    def test_classifies_clause_structure(self):
        self.assertEqual(ws.structure(sent("The agent reads the folder.")), "simple")
        self.assertEqual(ws.structure(sent("The agent reads the folder, and it writes a summary.")), "compound")
        self.assertEqual(ws.structure(sent("The agent stops because the folder is empty.")), "complex")
        self.assertEqual(ws.structure(sent("When it finishes, the agent saves; you review it.")), "compound-complex")
        self.assertEqual(ws.structure(sent("I wrote it, and then deleted it.")), "simple")

    def test_loose_sentence_succession_matches_strunk_example(self):
        strunk = (
            "The third concert of the subscription series was given last evening, and a large audience was in attendance. "
            "Mr. Edward Appleton was the soloist, and the Boston Symphony Orchestra furnished the instrumental music. "
            "The former showed himself to be an artist of the first rank, while the latter proved itself fully deserving of its high reputation. "
            "The interest aroused by the series has been very gratifying to the Committee, and it is planned to give a similar series annually hereafter."
        )
        prompts = run(strunk)["prompts"]["loose_sentence_succession"]
        self.assertEqual(len(prompts), 1)
        self.assertEqual(prompts[0]["sentences"], 4)

    def test_repeated_simple_sentences_flag_only_at_long_runs(self):
        nine = " ".join(sentence(n) for n in (5, 20, 8, 30, 6, 25, 9, 18, 4))
        self.assertEqual(run(nine)["prompts"]["repeated_structure"], [])
        twelve = nine + " " + " ".join(sentence(n) for n in (22, 7, 15))
        self.assertEqual(len(run(twelve)["prompts"]["repeated_structure"]), 1)

    def test_repeated_opening_word(self):
        text = "It works. It breaks often today. Then we fix it. It returns again. It fails."
        prompts = run(text)["prompts"]["repeated_openers"]
        self.assertEqual(prompts[0]["opening_word"], "it")

    def test_openers_and_contractions(self):
        self.assertEqual(ws.opener(sent("But the plan failed.")), "transition")
        self.assertEqual(ws.opener(sent("Because it rained, we left.")), "subordinate")
        self.assertEqual(ws.opener(sent("Why does it fail?")), "question")
        self.assertEqual(ws.opener(sent("In practice, it works.")), "prepositional")
        text = "It's fine. We don't know. They're here. The dog's bowl is empty."
        self.assertEqual(run(text)["variety"]["contractions_per_100_sentences"], 75.0)


class Baseline(unittest.TestCase):
    def test_reports_percentile_against_baseline_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, lengths in enumerate([(5, 30, 9), (6, 28, 12), (4, 35, 10)]):
                pathlib.Path(tmp, f"post{i}.md").write_text(" ".join(sentence(n) for n in lengths))
            flat = " ".join(sentence(n) for n in (14, 15, 14))
            base = run(flat, "--baseline", f"{tmp}/*.md")["baseline"]
        self.assertEqual(base["files"], 3)
        self.assertEqual(base["metrics"]["sentence_length_cv"]["draft_percentile"], 0)


class LexicalVariety(unittest.TestCase):
    def test_repetitive_text_scores_lower_than_varied_text(self):
        flat = " ".join(["The plan is good and the plan is fine."] * 20)
        varied = ("Ravens wheel above granite ridges while hikers trade stories about storms, "
                  "maps, broken boots and stubborn mules. Later, lanterns flicker beside "
                  "a cold river as someone hums an old sailor's tune. ") * 3
        self.assertLess(ws.mattr(flat.lower().split(), 50), 0.3)
        self.assertGreater(run(varied)["variety"]["lexical_variety_mattr_50"],
                           run(flat)["variety"]["lexical_variety_mattr_50"])


if __name__ == "__main__":
    unittest.main()
