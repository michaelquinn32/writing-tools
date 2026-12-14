"""Tests for deterministic fact-preservation diffs via scripts/bluepencil.py compare.

Run: python3 -m unittest discover -s tests
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "bluepencil.py"


def run_compare(old_text: str, new_text: str, *, context: str | None = None,
                fail_on: str = "none") -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        old_p = root / "old.md"
        new_p = root / "new.md"
        old_p.write_text(old_text, encoding="utf-8")
        new_p.write_text(new_text, encoding="utf-8")
        cmd = [sys.executable, str(SCRIPT), "compare", str(old_p), str(new_p),
               "--json", "--fail-on", fail_on]
        if context is not None:
            ctx_p = root / "context.md"
            ctx_p.write_text(context, encoding="utf-8")
            cmd.extend(["--context", str(ctx_p)])
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        return proc.returncode, json.loads(proc.stdout)


class BluePencilCompare(unittest.TestCase):
    def test_preserved_facts_pass_cleanly(self):
        old = (
            'On 14 December 2026, Dana Okafor sent the $22,000 proposal. '
            'The note said "check every figure" and linked to [Vale](https://vale.sh/).\n'
        )
        new = (
            'Dana Okafor sent the $22,000 proposal on 14 December 2026. '
            'Her note said "check every figure" and pointed to [Vale](https://vale.sh/).\n'
        )
        rc, data = run_compare(old, new, fail_on="missing")
        self.assertEqual(rc, 0)
        self.assertEqual(data["missing"], {})
        self.assertEqual(data["added"], {})

    def test_dropped_number_and_link_fail_missing(self):
        old = "The pilot saved 15 minutes per patient. See [report](https://example.com/report).\n"
        new = "The pilot saved substantial time per patient.\n"
        rc, data = run_compare(old, new, fail_on="missing")
        self.assertEqual(rc, 1)
        self.assertIn("numbers", data["missing"])
        self.assertIn("links", data["missing"])

    def test_invented_number_fails_added_unless_in_context(self):
        old = "The team shortened intake time across the clinics.\n"
        new = "The team shortened intake time by 42% across the 6 clinics.\n"
        rc, data = run_compare(old, new, fail_on="added")
        self.assertEqual(rc, 1)
        self.assertIn("numbers", data["added"])

        ctx = "Measured result: 42% faster intake across 6 clinics.\n"
        rc_ctx, data_ctx = run_compare(old, new, context=ctx, fail_on="added")
        self.assertEqual(rc_ctx, 0)
        self.assertEqual(data_ctx["added"], {})

    def test_altered_quotation_is_flagged(self):
        old = 'The partner wrote "both exit interviews mentioned paperwork" in the email.\n'
        new = 'The partner wrote "both exit interviews blamed paperwork" in the email.\n'
        rc, data = run_compare(old, new, fail_on="missing")
        self.assertEqual(rc, 1)
        self.assertIn("quotes", data["missing"])


if __name__ == "__main__":
    unittest.main()
