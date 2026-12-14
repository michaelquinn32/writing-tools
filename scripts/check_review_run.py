#!/usr/bin/env python3
"""Check that a writing-review run directory records a complete, consistent review.

Usage: check_review_run.py <run-dir> [--draft <current-draft-path>]

The checker verifies the record, not the quality of the review. It fails when a
file the procedure requires is missing, when a reviewer result does not match the
contract, when a finding's passage is not in the snapshot, when a finding has no
validation verdict, or when report.md claims more than the record shows.

Exit status: 0 when the run passes, 1 when it fails, 2 on a usage error.
Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys

RESULT_STATUSES = {"complete", "partial", "failed"}
FINDING_KINDS = {"defect", "verification_needed", "ask_author", "editorial_judgment"}
PRIORITIES = {"blocker", "substantive", "suggestion"}
VERDICTS = {"supported", "disproved", "unresolved"}
REPORT_STATUSES = {"COMPLETE", "PARTIAL", "FAILED"}

RESULT_FIELDS = ("reviewer", "run_id", "snapshot_sha256", "status", "summary",
                 "sources_read", "coverage", "findings", "questions", "errors")
FINDING_FIELDS = ("id", "kind", "priority", "line_start", "line_end", "passage",
                  "title", "problem", "reader_impact", "basis", "proposed_action",
                  "author_decision")
MANIFEST_FIELDS = ("run_id", "original_path", "draft_sha256", "scope", "agents")

_STATUS_LINE = re.compile(r"^\s*\**Status:?\**:?\s*\**\s*([A-Z]+)", re.MULTILINE)
_SPACE = re.compile(r"\s+")


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(text: str) -> str:
    return _SPACE.sub(" ", text).strip()


def load_json(path: pathlib.Path, errors: list[str]):
    if not path.is_file():
        errors.append(f"missing {path.name}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{path.name} is not valid JSON: {exc}")
        return None


def check_finding(agent: str, finding, draft_lines: list[str], errors: list[str]) -> str | None:
    where = f"{agent}.json finding {finding.get('id', '?') if isinstance(finding, dict) else '?'}"
    if not isinstance(finding, dict):
        errors.append(f"{where}: is not an object")
        return None
    missing = [f for f in FINDING_FIELDS if f not in finding]
    if missing:
        errors.append(f"{where}: missing fields {', '.join(missing)}")
        return finding.get("id")
    if finding["kind"] not in FINDING_KINDS:
        errors.append(f"{where}: kind {finding['kind']!r} is not one of {sorted(FINDING_KINDS)}")
    if finding["priority"] not in PRIORITIES:
        errors.append(f"{where}: priority {finding['priority']!r} is not one of {sorted(PRIORITIES)}")
    start, end = finding["line_start"], finding["line_end"]
    if not (isinstance(start, int) and isinstance(end, int) and 1 <= start <= end <= len(draft_lines)):
        errors.append(f"{where}: lines {start}-{end} are outside the snapshot (1-{len(draft_lines)})")
        return finding["id"]
    span = normalize(" ".join(draft_lines[start - 1:end]))
    passage = normalize(str(finding["passage"]))
    if not passage:
        errors.append(f"{where}: passage is empty")
    elif passage not in span:
        errors.append(f"{where}: passage is not on lines {start}-{end} of draft.md: {passage[:60]!r}")
    return finding["id"]


def check_result(run: pathlib.Path, agent: str, manifest: dict, draft_lines: list[str],
                 errors: list[str]) -> tuple[str | None, set[tuple[str, str]]]:
    result = load_json(run / f"{agent}.json", errors)
    if result is None:
        return None, set()
    if not isinstance(result, dict):
        errors.append(f"{agent}.json: is not a JSON object")
        return None, set()
    missing = [f for f in RESULT_FIELDS if f not in result]
    if missing:
        errors.append(f"{agent}.json: missing fields {', '.join(missing)}")
    if result.get("reviewer") != agent:
        errors.append(f"{agent}.json: reviewer is {result.get('reviewer')!r}, expected {agent!r}")
    if result.get("run_id") != manifest["run_id"]:
        errors.append(f"{agent}.json: run_id {result.get('run_id')!r} does not match the manifest")
    if result.get("snapshot_sha256") != manifest["draft_sha256"]:
        errors.append(f"{agent}.json: snapshot_sha256 does not match the manifest")
    status = result.get("status")
    if status not in RESULT_STATUSES:
        errors.append(f"{agent}.json: status {status!r} is not one of {sorted(RESULT_STATUSES)}")
    if not (run / f"{agent}.invocation.txt").is_file():
        errors.append(f"missing {agent}.invocation.txt (the exact prompt sent to the reviewer)")
    keys: set[tuple[str, str]] = set()
    findings = result.get("findings", [])
    if not isinstance(findings, list):
        errors.append(f"{agent}.json: findings is not a list")
        findings = []
    for finding in findings:
        fid = check_finding(agent, finding, draft_lines, errors)
        if fid is not None:
            if (agent, str(fid)) in keys:
                errors.append(f"{agent}.json: finding id {fid!r} is not unique")
            keys.add((agent, str(fid)))
    return status, keys


def check_validation(run: pathlib.Path, manifest: dict, raw: set[tuple[str, str]],
                     errors: list[str]) -> None:
    data = load_json(run / "validation.json", errors)
    if data is None:
        return
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        errors.append('validation.json: expected an object with a "findings" list')
        return
    if data.get("run_id") != manifest["run_id"]:
        errors.append("validation.json: run_id does not match the manifest")
    seen: set[tuple[str, str]] = set()
    for entry in data["findings"]:
        if not isinstance(entry, dict):
            errors.append("validation.json: an entry is not an object")
            continue
        key = (str(entry.get("reviewer")), str(entry.get("id")))
        label = f"validation.json {key[0]}/{key[1]}"
        if key in seen:
            errors.append(f"{label}: more than one verdict")
        seen.add(key)
        if key not in raw:
            errors.append(f"{label}: no such raw finding")
        if entry.get("verdict") not in VERDICTS:
            errors.append(f"{label}: verdict {entry.get('verdict')!r} is not one of {sorted(VERDICTS)}")
        if not normalize(str(entry.get("evidence", ""))):
            errors.append(f"{label}: no evidence for the verdict")
    for agent, fid in sorted(raw - seen):
        errors.append(f"validation.json: no verdict for {agent}/{fid}")


def check_report(run: pathlib.Path, manifest: dict, statuses: dict[str, str | None],
                 stale: bool, errors: list[str]) -> None:
    path = run / "report.md"
    if not path.is_file():
        errors.append("missing report.md")
        return
    text = path.read_text(encoding="utf-8")
    match = _STATUS_LINE.search(text)
    if not match or match.group(1) not in REPORT_STATUSES:
        errors.append("report.md: no 'Status: COMPLETE|PARTIAL|FAILED' line")
        return
    claimed = match.group(1)
    if claimed == "COMPLETE":
        short = [a for a, s in statuses.items() if s != "complete"]
        if short:
            errors.append(f"report.md claims COMPLETE, but these reviewers have no complete result: {', '.join(short)}")
    if manifest.get("agent_substitution") and not re.search(r"^\s*\**Substitution:", text, re.MULTILINE):
        errors.append("manifest records agent_substitution, but report.md has no 'Substitution:' line")
    if stale and "STALE" not in text:
        errors.append("the draft changed after the snapshot, but report.md does not say STALE")


def check_run(run: pathlib.Path, current_draft: pathlib.Path | None = None) -> list[str]:
    errors: list[str] = []
    manifest = load_json(run / "manifest.json", errors)
    if not isinstance(manifest, dict):
        if manifest is not None:
            errors.append("manifest.json: is not a JSON object")
        return errors
    missing = [f for f in MANIFEST_FIELDS if f not in manifest]
    if missing:
        errors.append(f"manifest.json: missing fields {', '.join(missing)}")
        return errors
    if manifest["run_id"] != run.name:
        errors.append(f"manifest.json: run_id {manifest['run_id']!r} is not the directory name {run.name!r}")
    agents = manifest["agents"]
    if not (isinstance(agents, list) and agents and all(isinstance(a, str) for a in agents)):
        errors.append("manifest.json: agents must be a non-empty list of agent IDs")
        return errors

    draft = run / "draft.md"
    if not draft.is_file():
        errors.append("missing draft.md")
        return errors
    if sha256(draft) != manifest["draft_sha256"]:
        errors.append("draft.md does not match draft_sha256 in the manifest")
    draft_lines = draft.read_text(encoding="utf-8").splitlines()

    statuses: dict[str, str | None] = {}
    raw: set[tuple[str, str]] = set()
    for agent in agents:
        status, keys = check_result(run, agent, manifest, draft_lines, errors)
        statuses[agent] = status
        raw |= keys
    check_validation(run, manifest, raw, errors)

    original = current_draft or pathlib.Path(manifest["original_path"])
    stale = original.is_file() and sha256(original) != manifest["draft_sha256"]
    check_report(run, manifest, statuses, stale, errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("run_dir", type=pathlib.Path)
    parser.add_argument("--draft", type=pathlib.Path,
                        help="current draft, to detect a STALE review (default: original_path in the manifest)")
    args = parser.parse_args(argv)
    if not args.run_dir.is_dir():
        print(f"not a directory: {args.run_dir}", file=sys.stderr)
        return 2
    errors = check_run(args.run_dir.resolve(), args.draft)
    if errors:
        print(f"FAIL {args.run_dir}")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"PASS {args.run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
