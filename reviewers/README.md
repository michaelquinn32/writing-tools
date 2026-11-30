# Reviewers

One review procedure serves the blog, the book and the consulting offers. Three
read-only OpenCode subagents review one draft from separate perspectives; a
dispatcher in the main session freezes inputs, collects results, validates the
criticisms and reports decisions for the author.

| OpenCode agent ID | Brief | Assignment |
|---|---|---|
| `requirements-reviewer` | [requirements-and-argument.md](./requirements-and-argument.md) | Requirements coverage, structure and argument quality. |
| `evidence-reviewer` | [evidence-and-provenance.md](./evidence-and-provenance.md) | Source support, research interpretation and provenance. |
| `style-reviewer` | [style-and-reader.md](./style-and-reader.md) | House voice and accessibility for the intended reader. |

- [contract.md](./contract.md) owns finding priorities, boundaries and the result format.
- [deslop.md](./deslop.md) assigns Deslop's reasoning, provenance and prose checks to
  the three reviewers. Its Vale alerts are advisory and never override the voice guide.
- [dispatch.md](./dispatch.md) is the procedure itself: prepare, dispatch, validate,
  report.

The voice lives in [`../guides/voice.md`](../guides/voice.md) and lint and statistics
in [`../guides/writing-qa.md`](../guides/writing-qa.md). Drafting practice lives in
[`../guides/writing-workflow.md`](../guides/writing-workflow.md).

## Registration

[`../opencode/shared.json`](../opencode/shared.json) is the canonical OpenCode
registration: the three agents, their read-only permissions, the `/review-writing`
command and an `instructions` entry that loads the voice guide into every session. Each project copies it into its own `opencode.jsonc` with:

```bash
mise run opencode-sync          # runs writing-tools/scripts/opencode-sync
```

The script replaces only those keys and leaves the project's other settings alone.
`--check` reports drift without writing. Change the registration here, never in a
project's copy.

## Run

Only on the author's explicit request:

```text
/review-writing <draft-path> [scope]
```

The command expands `dispatch.md` in the main session. Children cannot edit files,
run shell commands or launch other agents; only the evidence reviewer can fetch or
search the web. All inherit the invoking session's model; there is no claim of
model diversity. OpenCode adds project instructions to child sessions, so isolation
means withholding task-specific prep and other reviews, not a guarantee that
children receive no ambient context.

## What each project supplies

Each project's `AGENTS.md` has a "Writing review" section naming:

- the intended reader;
- where agreed requirements come from (a chapter outline, a post brief, an offer's
  copy brief);
- source records and author accounts the evidence reviewer may open;
- optional voice samples;
- extra checks, such as the book's `mise run check-links`.

Review records live in the project's `.local/reviews/`, which Git ignores. They can
include unpublished text and private-source excerpts; never commit them to a public
repository or treat them as publishable material without checking their contents.

This is a prompt-driven procedure, not a script-enforced state machine. The
dispatcher must verify and report completion; configuration discovery does not prove
review quality.
