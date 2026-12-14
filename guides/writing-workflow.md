# Writing workflow

Use this procedure for drafts and substantive revisions in every project: blog
posts, book chapters and consulting offers. The [voice guide](./voice.md) governs
the prose. This document governs how to prepare, draft and revise it; review
follows [`../reviewers/dispatch.md`](../reviewers/dispatch.md). Neither replaces
author approval.

## Set up the work

Record the intended reader, central question, author position and scope in a
short brief. Separate agreed requirements from possibilities. A word budget
limits this draft; it is not a universal rule about good essays. The project's
`AGENTS.md` says where briefs live.

For authored essays, posts or chapters anchored in the author's own experience,
run an untidied interview before outlining (`/interview-draft` in OpenCode or
`/writing:interview-draft` in Claude Code; procedure in
[`../skills/interview-draft/SKILL.md`](../skills/interview-draft/SKILL.md)).
Start from a raw three-to-five-minute brain dump, build the spine from the
author's own phrases, mark missing author-only details inline as
`[TK: specific question]` and close with a short provenance note separating
author material from model contributions.

Prepare the relevant sources and author-supplied experience. Record what was
actually read and what remains unverified. Separate firsthand accounts, opinion,
hypothetical examples and externally checkable facts. Do not infer an anecdote
from a request for a personal voice.

Keep private research, client material and raw conversations out of public
repositories. A public-facing synthesis requested by the author is not permission
to copy its private source files into the blog.

## Draft a progression

Sketch how the reader's understanding changes. An incident can raise a question,
an example can make a distinction necessary and an objection can change the
proposal. Use the sequence the argument needs, not a mandatory anecdote or a
claim-caveat-verdict template.

Draft connected passages before polishing individual sentences. Reopen the
outline when a transition hides a missing inference. A smooth connection is not
evidence for that inference.

When an idea recurs, identify what the return adds: orientation, development, a
new application or payoff. Remove accidental restatement without renaming a
stable concept merely for variety. Preserve signposting, humor and personal
investment when they help the reader.

These practices adapt explanatory techniques from
[Scott Alexander](https://slatestarcodex.com/2016/02/20/writing-advice/) and
[Dean W. Ball](https://www.hyperdimensional.co/p/out-of-thin-air), not their
identities or political positions. The research record
(`post-elements/analysis-2026-11-13-writing-tools-and-review.md` in the blog,
"Source readings") contains the eleven-text sample and its limits. The techniques
are editorial hypotheses, not proven causes of reader comprehension.

## Checks while drafting

Keep drafting moving. Use targeted source or mechanical checks as an edit needs
them; do not run a full review or a full prose-lint cycle after every change. The
[Writing QA guide](./writing-qa.md) explains `mise run lint-prose`, `mise run stats`,
`writing-tools/scripts/bluepencil.py compare` for deterministic post-edit fact
checks, and how to read their output. After any substantive agent rewrite, run
`bluepencil.py compare <before> <after>` (passing `--context <notes>` for newly
authorized facts) so dropped numbers, dates, names, quotations or links do not
slip past review.

## Review when requested

Start agent review only when Michael explicitly asks for it. Drafting an outline,
producing a new version or addressing author comments does not authorize a panel.
Then run `/review-writing <draft-path>`, which follows
[`../reviewers/dispatch.md`](../reviewers/dispatch.md). Do not invoke the
code-focused `pr-review` or `pre-submit-review` workflows for prose.

## Author handoff and recheck

Open the complete draft in tuicr at the handoff. Read saved author comments before
editing. Keep proposed edits distinct from accepted decisions; closing a review
window does not mean approval. Opening tuicr for Michael is not agent review.

If the author is already reviewing the draft, keep additional agent review
read-only until their comments are collected. After revision, check the requested
changes and their effects elsewhere. Reread the ending against the opening.

Keep time, document quality and author understanding separate. Neither fewer
alerts nor a more polished document proves that the author learned more.
