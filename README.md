# writing-tools

The shared writing tooling for Michael Quinn's blog, book and consulting offers.
Each of those repositories vendors this one as a Git submodule at `writing-tools/`.
Change the tooling here, then update the submodule pointer in each consumer.

## Contents

| Path | What it is |
| --- | --- |
| `reviewers/` | The three read-only reviewer briefs (requirements and argument, evidence and provenance, style and reader), their shared result contract, the Deslop assignments and the dispatch procedure. |
| `guides/writing-workflow.md` | The writing and review procedure for blog drafts. |
| `styles/Blog/` | The custom Vale style (`AvgSentenceLength`). |
| `styles/config/vocabularies/Blog/` | The shared spelling accept-list. |
| `scripts/vale-sync` | Downloads the pinned Vale packages and copies the shared style and vocabulary into the consumer. |
| `scripts/writing_stats.py` | Offline sentence-length and readability statistics. Python standard library only. |

## What stays in each consumer

- `AGENTS.md`. The voice guide stays in the blog's `AGENTS.md`; the book and the
  consulting offers read it through their `blog/` submodule. Project audience,
  requirements and house rules stay in each project's own `AGENTS.md`.
- `.vale.ini`, which pins Vale packages by release URL and names the vocabularies.
- Project-only vocabularies, such as `Book` and `Offers`.
- `mise.toml` tasks, which call the scripts here.
- Agent registration, such as the book's `opencode.jsonc`.

## Use in a consumer

```bash
git submodule add https://github.com/michaelquinn32/writing-tools.git writing-tools
git submodule update --init      # after a fresh clone
mise run vale-sync              # runs writing-tools/scripts/vale-sync
```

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
