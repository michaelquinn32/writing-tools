# Chapter reviewers

Three read-only OpenCode subagents review one chapter from separate perspectives.
Their definitions live in the writing-tools repository. A consuming project vendors
it as the `writing-tools/` submodule, and that project's `opencode.jsonc` loads them
with file references. No global installation or copied agent files are needed.

| OpenCode agent ID | Definition | Assignment |
|---|---|---|
| book-requirements-reviewer | [requirements-and-argument.md](./requirements-and-argument.md) | Requirements coverage, structure and argument quality. |
| book-evidence-reviewer | [evidence-and-provenance.md](./evidence-and-provenance.md) | Source support, research interpretation and provenance. |
| book-style-reviewer | [style-and-reader.md](./style-and-reader.md) | House voice and accessibility for the intended professional reader. |

[contract.md](./contract.md) owns finding priorities, boundaries and result format.
[deslop.md](./deslop.md) assigns Deslop's reasoning, provenance and prose checks
to the existing reviewers. The pinned Vale package runs through `lint-prose-json`;
its alerts are advisory and do not override house voice or author calibration.
[dispatch.md](./dispatch.md) owns the dispatch and validation procedure, modeled on
the separation of collection, validation and author decisions in ai-config's
pr-review workflow. This is not an invocation of that code-specific workflow.

The narrative-writing research (`research/narrative-writing-and-review.md` in the book)
informs the existing assignments: trace the reader's progression, check implied
inferences and explain what a proposed edit could lose. It adds no reviewer,
competing voice guide or result format.

## Run

Run this procedure when Michael explicitly requests chapter review. Do not launch
it automatically for a draft, outline, revision or author-comment pass. The
dispatcher and three reviewers remain read-only. A narrower requested check does
not require the full panel. No hook or agent framework triggers this command.

In OpenCode, from the book project:

```text
/review-writing chapters/ch00-introduction/draft.md
```

The repository-local `/review-writing` command uses the same dispatch template as
the existing command, which remains available:

```text
/review-chapter chapters/ch00-introduction/draft.md
```

The command expands [dispatch.md](./dispatch.md) in the main session. It freezes
the target, dispatches the three agents and saves raw results plus a validated
report. The dispatcher can create review records; children cannot edit files,
run shell commands, invoke integrations or launch other agents. Only the evidence
reviewer can fetch or search the web. All inherit the invoking session's model;
there is no provider-specific pin or claim of model diversity.

Review records live under `.local/chapter-reviews/`, which is ignored by Git.
They can include unpublished text and private-source excerpts; do not upload them
or treat them as public Chapter 5 material without checking their contents.

The registered command is a prompt-driven procedure, not a script-enforced state
machine. The dispatcher must verify and report completion. Configuration discovery
does not prove review quality. The earlier Introduction pilot is recorded in the
book's status log; author calibration and seeded-case testing of the expanded
narrative guidance remain pending. OpenCode also adds project instructions and references to child sessions,
so isolation means withholding task-specific prep and other reviews, not a guarantee
that children receive no ambient context.

## Ownership

These reviewer briefs began as the book's chapter review. The writing-tools
repository is now their single source; the book, blog and consulting-offers
repositories vendor it. Keep the canonical voice in the blog's `AGENTS.md`, not
copied into each definition. Project requirements and audience stay in the
consuming project's own `AGENTS.md`.
