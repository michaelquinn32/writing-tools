---
name: review-writing
description: Review a blog post, book chapter or offer draft with the three read-only writing reviewers, validate their findings, check the run record and save a report. Does not edit the draft. Run only when the author explicitly asks for a review.
argument-hint: <draft-path> [scope]
disable-model-invocation: true
---

# Review a draft

Review target and requested scope: $ARGUMENTS

Read `writing-tools/reviewers/dispatch.md` in the project, the version the project
pins as a submodule, and follow it exactly. Only when the project has no
`writing-tools/` submodule, read `${CLAUDE_PLUGIN_ROOT}/reviewers/dispatch.md`
instead and say so in the report. It is the procedure; this file only maps it onto
Claude Code.

- The three reviewers are this plugin's agents. Dispatch them with the Agent tool as
  `writing:requirements-reviewer`, `writing:evidence-reviewer` and
  `writing:style-reviewer`, in one message so they run in parallel. Do not replace
  them with general-purpose agents. If one is not available, stop and say which.
- In the manifest, the result file names and each result's `reviewer` field, use the
  role IDs without the `writing:` prefix, as `dispatch.md` says.
- Each reviewer returns its JSON as its final message. Save it to
  `<agent-id>.json` at once, before you read the next one.
- Paths in `dispatch.md` that start with `writing-tools/` refer to the project's
  submodule. When the project has no submodule, use the same path under
  `${CLAUDE_PLUGIN_ROOT}/`.
- The last step is the run checker, from the same place. Do not present the report
  until it prints `PASS`.
