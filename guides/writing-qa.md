# Writing QA

Vale audits prose quality and AI-writing tells, deterministically and offline. It is the primary
signal. An optional commercial API can be used as a pre-publish sanity check. Both are
CLI/scriptable so an agent can shell out to them.

**Vale + style packages (the primary check).** Deterministic prose linting. Vale is pinned in
`mise.toml`; the style packages are declared in `.vale.ini` and fetched by `vale sync`.

```bash
mise run vale-sync                                   # one-time / after editing .vale.ini
mise run lint-prose <file.md>        # human-readable
mise run lint-prose-json <file.md>   # JSON for an agent to parse
```

Style packages: `write-good`, `proselint`, `alex`, `Readability` (Vale Hub), plus
[`ai-tells`](https://github.com/tbhb/vale-ai-tells). Every package is pinned by release URL;
see the writing-tools README for why, which detects
AI-writing tells (structure announcements, rhetorical self-answers, verb tricolons, sycophancy,
buzzwords). The AI-tells style is the closest thing to a "GPTisms" ruleset.

Some rules are disabled in `.vale.ini` on purpose, and should stay disabled:

- **`ai-tells.SemicolonUsage`** flags a semicolon joining a comma-free clause as an AI tell (at
  error level). The voice guide (`voice.md`) does the opposite; it *prefers* a semicolon over an em
  dash. Leaving this on would flag the author's signature construction on nearly every paragraph.
- **`write-good.E-Prime`** flags every use of "to be." That is a fringe stylistic exercise, not a
  quality signal, and it is pure noise for this author.

Note on spelling: `Vale.Spelling` flags technical terms and names (Bazel, Terraform, Clippy,
Starlark, Dafny, Delphos, and so on). Shared terms belong in `styles/config/vocabularies/Blog/accept.txt` in writing-tools;
project-only terms belong in the project's own vocabulary (`Book`, `Offers`). Add terms
rather than silencing the check wholesale.

The Vale configuration also includes [Deslop v0.3.0](https://github.com/JMill/deslop/tree/v0.3.0).
Treat its lexical and structural matches as advisory, not proof of poor writing or
machine authorship. House voice takes precedence over generic anti-slop prescriptions.
Explain a passage's cost to the reader before changing it; preserve useful signposting,
meaningful contrasts, justified uncertainty and faithful quotations. Do not apply automatic
word substitutions or count overlapping lint reports as separate writing problems.

Treat `ai-tells` findings as a prompt to reread, not an automatic rewrite: the ruleset assumes
a docs register, and this writing is more personal, so some flags (a deliberate tricolon, an
"of course") are fine on a second look. Fix the real tells; keep the voice.

**Statistical signal (deterministic; useful, not a gate).** There are two kinds of "statistical"
signal, and they are not the same. Deterministic readability and sentence-distribution metrics
are genuinely useful for finding places to improve, and carry no false-positive problem. Use
them. (The ML-based AI *detectors* are the ones to treat cautiously; see the commercial API note
below.)

Vale reports the standard readability grades (Flesch-Kincaid, Gunning-Fog, SMOG, LIX, and so on).
Their built-in thresholds are tuned for docs/marketing (grade <= 8, reading-ease >= 70) and do
not fit long-form analytical prose, so `.vale.ini` demotes them to `suggestion`: read the score
for trend, not compliance. A grade of ~10 is normal and fine here.

For the signal Vale cannot compute (it only has aggregate counts), use the stats script:

```bash
mise run stats <file.md>
```

It runs `writing-tools/scripts/writing_stats.py`, offline and standard-library only. It
measures body prose only: front matter, headings, code, tables, block quotes and footnote
definitions are excluded, so a long footnote no longer reads as the longest sentence. It
reports:

- the sentence-length distribution (mean, standard deviation, minimum, maximum and counts
  of short and long sentences) and two reading grades;
- paragraph sizes (count, mean and maximum sentences, mean and spread of words);
- `prompts.long_paragraphs`: paragraphs with more than five sentences, the house limit of
  "rarely more than 4-5";
- `prompts.similar_sentence_runs`: four or more consecutive sentences within three words
  of each other in length, read through adjacent paragraphs until a heading, list or
  quotation interrupts;
- `prompts.similar_paragraph_runs`: four or more consecutive paragraphs whose word counts
  sit within 20% of each other;
- `lexical_variety`: the moving-average type-token ratio over 50-word windows (share of
  distinct words per window; higher means more varied vocabulary).

Each prompt carries a line number and the opening words. Flags such as
`--max-paragraph-sentences` and `--sentence-run-tolerance` change the thresholds; see
`--help`.

The point of these measurements is to catch flattening. Variance in sentence and
paragraph length and varied, precise vocabulary are positives; a low standard deviation,
a low `lexical_variety` score and the run prompts mark where prose has gone flat. Treat a
flagged run as a real candidate for revision: reread it aloud and rework it so the rhythm
follows the thoughts. A long paragraph that holds one developing thought can stay. Fix
flatness by rethinking the passage, not by mechanically splitting, padding or merging
sentences, and do not treat any metric as proof of voice quality or AI authorship. The
custom `Blog.AvgSentenceLength` Vale metric also flags a runaway average.

**Commercial API (optional, pre-publish only).** No install; an HTTP call with an API key in an
env var (e.g. GPTZero at `api.gptzero.me/v2/predict/text`, or Originality.ai). These are
statistical AI-detectors with meaningful false-positive rates, so treat any score as advisory,
never a gate. Reserve it for a final pre-publish check given cost and latency; do not call it
per-revision. Verify the current endpoint/auth against the vendor's docs before relying on it.

(A local statistical detector, Binoculars, was evaluated and dropped: it is GPU-bound and has a
high real-world false-positive rate. Do not reintroduce it without a good reason.)

**Tools that do NOT exist (do not try to install them).** Some AI-generated install guides
reference `agent-style` and `anywhere-agents` as pip packages, and `vale-ai-writing` /
"ammil-industries" as the AI-tells Vale style. None of these are real. The AI-tells style is
`tbhb/vale-ai-tells`. If a new writing tool is proposed, verify it resolves to a real
repo/package before adding it to `mise.toml` or `.vale.ini`.
