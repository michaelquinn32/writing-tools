# Review a book chapter

Review target: $ARGUMENTS

Act as dispatcher, not as any of the three initial reviewers. Run a read-only
chapter review; do not fix the manuscript, post comments, commit or publish.

## Prepare

1. Resolve the target to one existing chapter draft. Accept a chapter number,
   chapter folder or draft path. If absent or ambiguous, ask for the target and stop.
2. Read `writing-tools/reviewers/README.md` and `writing-tools/reviewers/contract.md` from the book root. Confirm
   the three configured agents exist. If unavailable, report which are missing;
   do not silently replace them with one general review.
3. Create a new run directory under `.local/chapter-reviews/` with a unique name.
   Never overwrite a previous run. Copy the draft byte-for-byte to `chapter.md`.
   Compute its SHA-256. Record the original path, repository root, timestamp, draft
   hash and the three planned agent IDs in `manifest.json`.
4. Freeze the applicable reviewer instructions, shared contract, `writing-tools/reviewers/deslop.md`,
   canonical blog guide and book audience guidance in the run directory. Record
   their original paths and SHA-256 hashes in the manifest. Pass these paths
   explicitly. Resolve any references in frozen files against their original locations.
5. Build `requirements.md` from the chapter's agreed brief and explicit author
   decisions. Give each requirement an ID and a source locator. Keep optional ideas
   and unresolved decisions separate; do not silently turn the whole outline into
   mandatory requirements. Record uncertainty about approval. Freeze the source
   brief as well. Record the requirements packet's hash in the manifest.
6. Run `mise run vale-sync` before linting to resolve the packages pinned in
   `.vale.ini`. Record the Vale version, freeze `.vale.ini` and record hashes of
   the synced Deslop rule files with the review inputs. Preserve sync failures
   explicitly; do not claim a completed Deslop check when its rules are unavailable.
   Run `mise run check-links`, `mise run lint-prose-json` and `mise run stats` for
   the original draft, retaining stdout, stderr and exit codes in the run directory.
   Verify the original draft hash still matches the snapshot after these commands.
   If it changed, stop and prepare a new run. Non-zero lint findings are review
   inputs, not reasons to suppress the substantive reviewers. A missing or failed
   check must be visible in the report.
   Preserve raw lint output, including `Deslop.*` alerts, for the style reviewer.
   Do not auto-fix the draft.

## Dispatch and collect

Launch three fresh child sessions in one parallel dispatch:

- `book-requirements-reviewer`: snapshot, shared contract, frozen assignment,
  requirements packet and relevant book-map or neighboring-summary excerpts.
- `book-evidence-reviewer`: snapshot, shared contract, frozen assignment, original
  source-resolution paths and relevant source records or author accounts.
- `book-style-reviewer`: snapshot, shared contract, frozen assignment, frozen style
  and audience guidance, optional voice samples and mechanical-check outputs.
  Do not send the outline, requirements packet, research notes or book map.

Every invocation includes the run ID, draft hash, snapshot path, original draft
path, frozen Deslop guidance and permitted context paths. Save each exact invocation
in the run directory.
Tell each child to read its frozen assignment and contract, return contract JSON
only and make no file changes. Do not supply conversation history or other reviews.

Persist each returned object immediately in a separate result file. Record the
child session ID. Check JSON validity, reviewer ID, run ID, draft hash, required
fields, coverage and passage anchors against the snapshot before accepting it.
A complete review needs all three completed assignments; an empty findings array
is not a missing result. An unfinished source check must remain explicitly unverified.

Retry a failed or malformed result once, using only the original packet plus the
specific error. Save both attempts. If still incomplete, report PARTIAL and name
what was not checked. Never infer "no issues" from failure or silence.

## Validate and report

Keep raw findings unchanged. Validate each proposed criticism by opening its actual
passage and, where needed, source. Preserve `supported`, `disproved` or `unresolved`
validation separately; label editorial judgments as judgments. Do not validate by
   vote, confidence or restating the reviewer's reasoning. Check that the finding
   identifies the passage's job and a concrete reader cost. Test repetition concerns
   against the whole chapter. Compare proposed wording with the original in both
   directions for lost or added facts, scope, uncertainty, stance and narrative
   payoff; retaining the passage is an available decision. Save these decisions in
   `validation.json` with evidence.

Deduplicate supported concerns while retaining their original IDs. Write `report.md`
with requirements coverage, factual-check gaps, prioritized findings and the decisions
needed from the author. Include missing reviewers/checks and source-access failures.
Record each author's disposition as pending until the author decides. Do not treat
the report as publication approval.

Compare the current draft hash to the reviewed snapshot before presenting results.
If different, label the review STALE; it still describes the snapshot, not the latest
draft. Return the report path and the few consequential questions. Revisions require
a separate author request. A later targeted recheck uses a new snapshot and consults
prior dispositions without showing old findings to initial reviewers as consensus.

When assessing this guidance itself, distinguish the earlier chapter pilot from
calibration of the new narrative checks. Test clean passages, accidental repetition,
a useful recurring image, necessary signposting, unexplained terminology and a
smooth but unsupported inference. Keep author acceptance, rejection and reasons.
More findings, fewer lint alerts or lower reading grades do not establish improvement.
Do not add a repetition tool or another reviewer until a pilot shows a useful gap.
