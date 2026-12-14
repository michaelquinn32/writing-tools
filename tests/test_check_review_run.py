"""Tests for scripts/check_review_run.py. Run: python3 -m unittest discover -s tests"""

import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))

import check_review_run as crr  # noqa: E402

AGENTS = ["requirements-reviewer", "evidence-reviewer", "style-reviewer"]
DRAFT = "# Title\n\nThe first claim is bold.\nIt continues here\nacross two lines.\n"


def finding(fid, line_start, line_end, passage):
    return {
        "id": fid, "kind": "defect", "priority": "substantive",
        "line_start": line_start, "line_end": line_end, "passage": passage,
        "title": "t", "problem": "p", "reader_impact": "r", "basis": "b",
        "proposed_action": "a", "author_decision": "d",
    }


class Run:
    """A valid three-reviewer run that each test then breaks in one way."""

    def __init__(self, root: pathlib.Path):
        self.dir = root / "run-1"
        self.dir.mkdir()
        self.original = root / "post.md"
        self.original.write_text(DRAFT, encoding="utf-8")
        (self.dir / "draft.md").write_text(DRAFT, encoding="utf-8")
        self.sha = hashlib.sha256(DRAFT.encode()).hexdigest()
        self.manifest = {"run_id": "run-1", "original_path": str(self.original),
                         "draft_sha256": self.sha, "scope": "full", "agents": AGENTS}
        self.results = {a: self.result(a) for a in AGENTS}
        self.results["style-reviewer"]["findings"] = [
            finding("sty-1", 3, 3, "first claim is bold"),
            finding("sty-2", 4, 5, "continues here across two"),
        ]
        self.validation = {"run_id": "run-1", "findings": [
            {"reviewer": "style-reviewer", "id": "sty-1", "verdict": "supported", "evidence": "line 3"},
            {"reviewer": "style-reviewer", "id": "sty-2", "verdict": "disproved", "evidence": "line 4"},
        ]}
        self.report = "# Review\n\nStatus: COMPLETE\n"

    def result(self, agent):
        return {"reviewer": agent, "run_id": "run-1", "snapshot_sha256": self.sha,
                "status": "complete", "summary": "s", "sources_read": [], "coverage": [],
                "findings": [], "questions": [], "errors": []}

    def write(self):
        (self.dir / "manifest.json").write_text(json.dumps(self.manifest))
        for agent, result in self.results.items():
            (self.dir / f"{agent}.json").write_text(json.dumps(result))
            (self.dir / f"{agent}.invocation.txt").write_text("prompt")
        (self.dir / "validation.json").write_text(json.dumps(self.validation))
        (self.dir / "report.md").write_text(self.report)
        return crr.check_run(self.dir)


class CheckReviewRun(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.run_ = Run(pathlib.Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def assertFails(self, errors, fragment):
        self.assertTrue(any(fragment in e for e in errors), f"{fragment!r} not in {errors}")

    def test_valid_run_passes(self):
        self.assertEqual(self.run_.write(), [])

    def test_ask_author_kind_is_accepted(self):
        self.run_.results["style-reviewer"]["findings"][0]["kind"] = "ask_author"
        self.assertEqual(self.run_.write(), [])

    def test_missing_reviewer_result_fails(self):
        self.run_.write()
        (self.run_.dir / "evidence-reviewer.json").unlink()
        errors = crr.check_run(self.run_.dir)
        self.assertFails(errors, "missing evidence-reviewer.json")
        self.assertFails(errors, "claims COMPLETE")

    def test_missing_invocation_fails(self):
        self.run_.write()
        (self.run_.dir / "style-reviewer.invocation.txt").unlink()
        self.assertFails(crr.check_run(self.run_.dir), "style-reviewer.invocation.txt")

    def test_partial_reviewer_cannot_be_reported_complete(self):
        self.run_.results["evidence-reviewer"]["status"] = "partial"
        self.assertFails(self.run_.write(), "claims COMPLETE")

    def test_partial_reviewer_reported_partial_passes(self):
        self.run_.results["evidence-reviewer"]["status"] = "partial"
        self.run_.report = "Status: PARTIAL\n"
        self.assertEqual(self.run_.write(), [])

    def test_wrong_hash_in_result_fails(self):
        self.run_.results["style-reviewer"]["snapshot_sha256"] = "0" * 64
        self.assertFails(self.run_.write(), "snapshot_sha256")

    def test_edited_snapshot_fails(self):
        self.run_.write()
        (self.run_.dir / "draft.md").write_text(DRAFT + "extra\n")
        self.assertFails(crr.check_run(self.run_.dir), "draft.md does not match")

    def test_passage_not_on_cited_lines_fails(self):
        self.run_.results["style-reviewer"]["findings"][0]["line_start"] = 4
        self.run_.results["style-reviewer"]["findings"][0]["line_end"] = 4
        self.assertFails(self.run_.write(), "passage is not on lines 4-4")

    def test_invented_passage_fails(self):
        self.run_.results["style-reviewer"]["findings"][0]["passage"] = "a sentence nobody wrote"
        self.assertFails(self.run_.write(), "passage is not on lines")

    def test_finding_without_verdict_fails(self):
        self.run_.validation["findings"].pop()
        self.assertFails(self.run_.write(), "no verdict for style-reviewer/sty-2")

    def test_verdict_for_unknown_finding_fails(self):
        self.run_.validation["findings"].append(
            {"reviewer": "style-reviewer", "id": "sty-9", "verdict": "supported", "evidence": "x"})
        self.assertFails(self.run_.write(), "no such raw finding")

    def test_verdict_without_evidence_fails(self):
        self.run_.validation["findings"][0]["evidence"] = " "
        self.assertFails(self.run_.write(), "no evidence")

    def test_validation_as_bare_list_fails(self):
        self.run_.validation = self.run_.validation["findings"]
        self.assertFails(self.run_.write(), '"findings" list')

    def test_bad_enum_values_fail(self):
        f = self.run_.results["style-reviewer"]["findings"][0]
        f["kind"], f["priority"] = "nit", "high"
        self.run_.validation["findings"][0]["verdict"] = "agree"
        errors = self.run_.write()
        for fragment in ("kind 'nit'", "priority 'high'", "verdict 'agree'"):
            self.assertFails(errors, fragment)

    def test_substitution_must_be_reported(self):
        self.run_.manifest["agent_substitution"] = "general-purpose agents ran the briefs"
        self.assertFails(self.run_.write(), "Substitution:")
        self.run_.report += "Substitution: general-purpose agents ran the briefs.\n"
        self.assertEqual(self.run_.write(), [])

    def test_changed_original_requires_stale_label(self):
        self.run_.original.write_text(DRAFT + "new line\n")
        self.assertFails(self.run_.write(), "STALE")
        self.run_.report = "Status: COMPLETE (STALE)\n"
        self.assertEqual(self.run_.write(), [])

    def test_report_without_status_fails(self):
        self.run_.report = "# Review\n\nAll good.\n"
        self.assertFails(self.run_.write(), "no 'Status:")

    def test_markdown_bold_status_is_accepted(self):
        self.run_.report = "**Status:** COMPLETE\n"
        self.assertEqual(self.run_.write(), [])

    def test_main_exit_codes(self):
        self.run_.write()
        self.assertEqual(crr.main([str(self.run_.dir)]), 0)
        (self.run_.dir / "report.md").unlink()
        self.assertEqual(crr.main([str(self.run_.dir)]), 1)
        self.assertEqual(crr.main([str(self.run_.dir / "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
