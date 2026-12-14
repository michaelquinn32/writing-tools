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

It runs `writing-tools/scripts/writing_stats.py`, offline and standard-library only. The
voice guide's "Rhythm and variety" section says why: the risk is a narrow distribution of
sentence and paragraph sizes, shapes and openings, not any single long sentence or
paragraph. The script measures body prose only; front matter, headings, code, tables,
block quotes, callout fences and footnote definitions are excluded.

It reports:

- **Distributions:** sentence length and paragraph size, each with a histogram and a
  coefficient of variation (CV: standard deviation divided by the mean; higher is wider).
- **Variety:** clause structure (simple, compound, complex, compound-complex), Strunk's
  loose sentences, sentence openers, contractions, questions and vocabulary variety
  (moving-average type-token ratio over 50-word windows).
- **Prompts**, each with a line number, the opening words and a suggestion:
  - `flat_sentence_rhythm`: 8 consecutive sentences with a length CV below 0.28;
  - `flat_paragraph_sizes`: 5 consecutive paragraphs with a word-count CV below 0.18;
  - `repeated_structure`: 10 simple sentences in a row, or 4 compound or complex ones;
  - `loose_sentence_succession`: 3 loose sentences in a row (Strunk's Rule 14);
  - `repeated_openers`: one word opening 4 of 5 consecutive sentences.

The thresholds were calibrated on 30 November 2026 against the 12 posts of 40 or more
sentences published in 2025 and 2026. Each prompt marks a stretch flatter or more
repetitive than roughly 95 to 99 percent of that published prose. Flags such as
`--sentence-min-cv` override them; see `--help`.

To compare a whole draft with the published posts, pass a baseline:

```bash
python3 writing-tools/scripts/writing_stats.py --baseline 'blog/_posts/202[56]-*.md' <file.md>
```

The `baseline` block gives each variety measure's value in the draft, the posts' median
and range, and the draft's percentile among them. A low percentile on sentence or
paragraph CV, contractions or questions shows where the draft is flatter or stiffer than
the published voice.

Treat each prompt as a real candidate for revision. Consolidate related sentences into a
longer one or break one out for impact. Paragraph size follows the main idea: merge
paragraphs that develop one idea, and give a separate idea its own short paragraph.
Let the new shape follow the relations between the ideas. Structure and opener labels
come from lexical heuristics, not a parser, so read the passage rather than trusting the
label. No metric establishes voice quality or AI authorship. The custom `Blog.AvgSentenceLength` Vale metric also flags a runaway average, and
`Blog.AmericanSpelling` catches recurring British spellings and idioms (`labelled`,
`judgement`, `wrong way round`) that slip into drafts.

**Deterministic fact-preservation diff (`bluepencil.py compare`).** Vendored from
[`danjdewhurst/blue-pencil`](https://github.com/danjdewhurst/blue-pencil) (MIT,
commit `b359bac165cbfb26d3a76c5717824956477a4f62`; see `scripts/LICENSE.blue-pencil`),
offline and standard-library only. Run it after any substantive agent rewrite to
check whether numbers, units, dates, proper names, quotations, code spans or
Markdown links disappeared or were invented:

```bash
python3 writing-tools/scripts/bluepencil.py compare before.md after.md
python3 writing-tools/scripts/bluepencil.py compare before.md after.md --context notes.md --json
python3 writing-tools/scripts/bluepencil.py compare before.md after.md --fail-on missing
```

Pass `--context <file>` when the revision drew authorized new facts from a brief
or research note. Treat every reported drop or addition as a prompt to inspect the
diff; the script reports drift and does not decide whether an intentional cut was
right.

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
