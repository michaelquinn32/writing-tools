# writing-tools

The shared writing tooling for Michael Quinn's blog, book and consulting offers.
Each of those repositories vendors this one as a Git submodule at `writing-tools/`.
Change the tooling here, then update the submodule pointer in each consumer.

## Contents

| Path | What it is |
| --- | --- |
| `guides/voice.md` | The canonical voice guide for all three projects. |
| `guides/writing-workflow.md` | How to prepare, draft and hand off a piece of writing. |
| `guides/writing-qa.md` | Vale and the stats script: what they check and how to read them. |
| `reviewers/` | The single review procedure: three read-only reviewer briefs, their result contract, the Deslop assignments and `dispatch.md`. |
| `opencode/shared.json` | The OpenCode registration for the reviewers, `/review-writing` and the voice guide. |
| `styles/Blog/`, `styles/config/vocabularies/Blog/` | The custom Vale style and the shared spelling accept-list. |
| `scripts/check_review_run.py` | Checks that a review run directory is complete and consistent. Standard library only. |
| `scripts/bluepencil.py` | Deterministic post-edit fact-preservation diff (`compare OLD NEW --context BRIEF`), voice profile and scan; vendored from `danjdewhurst/blue-pencil` (MIT, pinned commit `b359bac`). Standard library only. |
| `scripts/opencode-sync` | Writes `opencode/shared.json` into the consumer's `opencode.jsonc`; `--check` reports drift. |
| `scripts/vale-sync` | Downloads the pinned Vale packages and copies the shared style and vocabulary into the consumer. |
| `.claude-plugin/`, `skills/`, `agents/` | The Claude Code plugin `writing` (`/writing:interview-draft`, `/writing:review-writing`) and its local marketplace. |
| `scripts/writing_stats.py` | Sentence, paragraph, structure and vocabulary distributions, prompts for flat or repetitive stretches, and an optional baseline comparison with published posts. Standard library only. |
| `tests/` | `python3 -m unittest discover -s tests` |

## What stays in each consumer

- `AGENTS.md`: the project's format, audience, publishing rules and a "Writing review"
  section that supplies the reader, requirements, sources and extra checks to
  `reviewers/dispatch.md`. It points to the voice guide here instead of restating it.
- `.vale.ini`, which pins Vale packages by release URL and names the vocabularies.
- Project-only vocabularies, such as `Book` and `Offers`.
- `mise.toml` tasks (`vale-sync`, `opencode-sync`, `lint-prose`, `lint-prose-json`,
  `stats`), which call the scripts here.

## Use in a consumer

```bash
git submodule add https://github.com/michaelquinn32/writing-tools.git writing-tools
git submodule update --init      # after a fresh clone
mise run vale-sync              # runs writing-tools/scripts/vale-sync
mise run opencode-sync          # runs writing-tools/scripts/opencode-sync
```

### Claude Code

This repository is also a Claude Code plugin, `writing`, and its own one-plugin
marketplace, `writing-tools` (see `.claude-plugin/`). The plugin provides the
`/writing:interview-draft` and `/writing:review-writing` skills and the agents
`writing:requirements-reviewer`, `writing:evidence-reviewer` and
`writing:style-reviewer`. The review skill and agents read the same briefs and
`dispatch.md` as OpenCode; nothing is copied.

Enable it in each consumer, from the consumer's root:

```bash
claude plugin marketplace add michaelquinn32/writing-tools --scope project
claude plugin install writing@writing-tools --scope project
```

Both commands write `.claude/settings.json`, which is committed. The plugin is
enabled only in repositories whose settings enable it. Add a `CLAUDE.md` containing
`@AGENTS.md`, because Claude Code does not read `AGENTS.md` by itself.

Claude Code installs one cached copy of the plugin per user and registers a
marketplace name once per user, so the plugin version is independent of each
consumer's submodule pin. The skill therefore follows the consumer's pinned
`writing-tools/reviewers/dispatch.md`; the plugin supplies only the entry point and
the agent definitions.

`.claude-plugin/plugin.json` has no `version` on purpose. Claude Code then uses the
commit SHA as the version, so every pushed commit is a new version. Setting
`version` would pin the plugin until someone bumps it. To pick up a change, turn
on auto-update for `writing-tools` in `/plugin` (Marketplaces tab), or run:

```bash
claude plugin marketplace update writing-tools
claude plugin update writing@writing-tools --scope project   # in each consumer
```

To try uncommitted plugin changes for one session: `claude --plugin-dir ./writing-tools`.

### Checking a review run

`scripts/check_review_run.py <run-dir>` is the last step of `dispatch.md`. It
checks the run record: the manifest, the snapshot hash, one contract-valid result
and invocation per reviewer, passage anchors, one validation verdict per finding
and a report status the record supports. It does not judge the review's quality.

A consumer's `.gitignore` treats everything under `styles/` as generated, except
its own project vocabulary. To take a newer version of these tools:

```bash
git submodule update --remote writing-tools
git add writing-tools && git commit -m "Update writing-tools"
```

## Vale package pins

Vale 3.15.1 cannot compile the `alex`, `proselint` and `write-good` releases of
19 November 2026; they require Vale 3.28.1 or later. Consumers therefore pin the
earlier releases by URL, on one line. Upgrade Vale and these pins together:

```ini
Packages = https://github.com/vale-cli/write-good/releases/download/v0.4.1/write-good.zip, https://github.com/vale-cli/proselint/releases/download/v0.3.4/proselint.zip, https://github.com/vale-cli/alex/releases/download/v0.2.3/alex.zip, https://github.com/vale-cli/readability/releases/download/v0.1.1/Readability.zip, https://github.com/tbhb/vale-ai-tells/releases/download/v1.21.0/ai-tells.zip, https://github.com/JMill/deslop/releases/download/v0.3.0/Deslop.zip
```

## License

MIT. See `LICENSE`.
