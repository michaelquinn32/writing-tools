# Review a draft

Review target and requested scope: $ARGUMENTS

Act as dispatcher, not as any of the three initial reviewers. Run a read-only
review; do not fix the draft, post comments, commit or publish.

This is the single review procedure for every project that vendors writing-tools:
the blog, the book and the consulting offers. Each project's `AGENTS.md` has a
"Writing review" section that names its intended reader, where agreed requirements
come from, its source records, its voice samples and any extra checks. Read that
section first; it supplies the project details this procedure leaves open.

Run only on the author's explicit request. A new draft, outline, revision or
author-comment pass is not a review request. Honor a narrower requested scope,
such as one section or one assignment, instead of expanding it to the full panel.

## Prepare

1. Resolve the target to one existing prose file and the requested scope. Accept a
   path or a shorthand the project defines, such as a chapter number. With no path,
   use the document clearly identified in the conversation. If the target is absent
   or ambiguous, ask and stop. Do not choose the newest file.
2. Read `writing-tools/reviewers/README.md` and `writing-tools/reviewers/contract.md`.
   Confirm the three configured agents exist. If any is unavailable, report which;
   do not silently replace the panel with one general review.
3. Create a new run directory under the project's `.local/reviews/`, which Git
   ignores. Never overwrite a previous run, and never write review records inside
   tracked files of a public repository. Copy the draft byte-for-byte to `draft.md`.
   Compute its SHA-256. Record the original path, repository root, timestamp, draft
   hash, requested scope and the three planned agent IDs in `manifest.json`, under
   the keys `run_id` (the run directory's name), `original_path`, `repo_root`,
   `timestamp`, `draft_sha256`, `scope` and `agents`.
4. Freeze the applicable reviewer briefs, the contract, `writing-tools/reviewers/deslop.md`,
   `writing-tools/guides/voice.md`, `writing-tools/guides/writing-qa.md` and the
   project's `AGENTS.md` in the run directory. Record their original paths and
   SHA-256 hashes in the manifest. Resolve references in frozen files against their
   original locations.
5. Build `requirements.md`: the intended reader, central question, author position,
   scope and any word budget, from the project's agreed brief and explicit author
   decisions. Give each requirement an ID and a source locator. Keep optional ideas
   and unresolved decisions separate; do not turn a whole outline into mandatory
   requirements. Record uncertainty about approval. Freeze the source brief as well
   and record the packet's hash. If no brief exists, write the packet from the
   author's stated intent and mark it unconfirmed.
6. Run `mise run vale-sync`. Record the Vale version, freeze `.vale.ini` and record
   hashes of the synced Deslop rule files. Then run `mise run lint-prose-json` and
   `mise run stats` on the original draft, plus any extra checks the project names,
   such as the book's `mise run check-links`. Retain stdout, stderr and exit codes in
   the run directory. Distinguish prose alerts from an unavailable checker or a
   command failure; a missing or failed check must be visible in the report. Do not
   claim a completed Deslop check when its rules are unavailable. Non-zero lint
   findings are review inputs, not reasons to suppress the reviewers. Do not
   auto-fix the draft.
7. Verify the original draft hash still matches the snapshot. If it changed, stop
   and prepare a new run.

## Dispatch and collect

Launch three fresh child sessions in one parallel dispatch, not three turns in the
drafting conversation. Supply each only its packet:

- `requirements-reviewer`: snapshot, contract, frozen brief, requirements packet and
  relevant project-map excerpts (the book map and neighboring chapters, or related
  posts).
- `evidence-reviewer`: snapshot, contract, frozen brief, original source-resolution
  paths and the relevant source records or author accounts.
- `style-reviewer`: snapshot, contract, frozen brief, frozen voice, Writing QA and
  project guidance, optional voice samples and the lint and stats outputs. Do not
  send the outline, requirements packet, research notes or project map; prep notes
  explain away omissions the reader would meet.

Every invocation includes the run ID, draft hash, snapshot path, original draft
path, frozen Deslop guidance and permitted context paths. Save each exact invocation
in the run directory. Tell each child to read its frozen brief and the contract,
return contract JSON only and make no file changes. Do not supply conversation
history or other reviews. Reviewers must not dispatch further reviewers.

Persist each returned object immediately as `<agent-id>.json` in the run
directory, and the exact prompt as `<agent-id>.invocation.txt`. Use the role IDs
above as `<agent-id>` and as the result's `reviewer` value in every harness, even
when the harness names the agent differently. Record the child session ID. Check JSON validity, reviewer ID, run ID, draft hash, required
fields, coverage and passage anchors against the snapshot before accepting it.
A complete review needs all three completed assignments; an empty findings array
is not a missing result. An unfinished source check must remain explicitly
unverified.

Retry a failed or malformed result once, using only the original packet plus the
specific error. Save both attempts. If still incomplete, report PARTIAL and name
what was not checked. Never infer "no issues" from failure or silence. Separate
sessions reduce shared drafting context; they do not guarantee independent
judgments. Label a single-agent self-review as such, never as a completed panel.

## Validate

The dispatcher owns validation, not the initial reviewers. Keep raw findings
unchanged. Validate each criticism by opening its actual passage and, where needed,
its source. Record `supported`, `disproved` or `unresolved` separately, with
evidence, in `validation.json`, as
`{"run_id": "...", "findings": [{"reviewer": "<agent-id>", "id": "<finding id>",
"verdict": "supported", "evidence": "..."}]}`, with exactly one entry for each raw
finding; label editorial judgments as judgments. Do not
validate by vote, confidence or by restating the reviewer's reasoning.

For each finding, check that it identifies the exact passage, the passage's job and
a specific reader cost or unsupported inference, and whether it is a demonstrated
defect, a verification gap or an editorial judgment. "AI-sounding," "repetitive"
and "too long" are not findings without a specific explanation. Test repetition
concerns against the whole draft.

Prefer the smallest useful change and state what it could lose: evidence, scope,
uncertainty, voice, orientation or payoff. Keeping the passage can be the right
decision. Compare proposed wording with the original in both directions for added
or lost facts, scope, uncertainty and stance. An elegant rewrite or several matching
verdicts do not show that meaning was preserved.

## Report and hand off

Deduplicate supported concerns while retaining their original IDs. Write `report.md`.
Its first lines include `Status: COMPLETE`, `Status: PARTIAL` or `Status: FAILED`,
and `STALE` when it applies. If the configured agents were unavailable and the
manifest records an `agent_substitution`, add a `Substitution:` line that says what
ran instead. Write the report
with requirements coverage, factual-check gaps, prioritized findings and the
decisions needed from the author. Include missing reviewers, failed checks and
source-access failures. Record each author disposition as pending until the author
decides. The report is not publication approval.

Compare the current draft hash with the reviewed snapshot before presenting results.
If they differ, label the review STALE; it describes the snapshot, not the latest
draft.

Then check the record:

```bash
python3 writing-tools/scripts/check_review_run.py .local/reviews/<run-id>
```

It checks the record, not the quality of the review: required files, hashes, the
result contract, passage anchors, one verdict per finding and a status the record
supports. Do not present the report until it prints `PASS`. If it fails, fix the
record, not the check. When a reviewer result is missing, the honest fix is
`Status: PARTIAL`. Give the author the checker's final line with the report path. Return the report path and the few consequential questions. Revisions need a
separate author request. Reserve changes to the author's position and unresolved
editorial choices for the author. A later targeted recheck uses a new snapshot and
consults prior dispositions without showing old findings to initial reviewers as
consensus; name which sources were rechecked rather than calling it a fresh audit.

## Calibrating this procedure

Keep accepted, rejected and revised findings with the author's reasons in the
private run directories. When testing the reviewers, include clean passages, useful
repetition, a recurring image, necessary signposting, unexplained terminology and a
smooth but unsupported inference, not only seeded defects. More findings, fewer lint
alerts or lower reading grades do not establish improvement. Revise rules that
flatten the voice or create busywork. Do not add another reviewer, a numerical voice
score or an authorship detector as a publication gate.
