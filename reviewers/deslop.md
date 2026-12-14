# Deslop review guidance

Use [JMill/deslop v0.3.0](https://github.com/JMill/deslop/tree/v0.3.0)
as an additional review aid, not a competing voice guide. Its
[craft guide](https://github.com/JMill/deslop/blob/v0.3.0/docs/ANTI-SLOP-STYLE-GUIDE.md)
distinguishes surface patterns from missing thought. Vale checks the patterns;
the reviewers assess the reasoning. A phrase match proves neither poor writing
nor machine authorship. Do not perform automatic substitutions.

## Assignments

- **Requirements and argument:** apply the reasoning, disagreement and
  counterargument tests. Distinguish support from louder restatement. Identify
  the central position and test the strongest relevant objection. Do not demand
  a counterargument in every section or manufacture disagreement with settled facts.
- **Evidence and provenance:** apply the provenance test. Trace substantive claims,
  including vague appeals to research or expertise, to actual source material.
  Name a missing source when it affects support. Do not demand a citation for an
  opinion or repeat a source's affiliation on every mention.
- **Style and reader:** inspect lexical and structural alerts. Apply the
  specificity, sentence-contribution and adjective-deletion tests as questions,
  not instructions to cut. Identify what a passage contributes before proposing
  deletion. Orientation, rhythm, emphasis and narrative payoff count as contributions.

## Judgment and output

The canonical voice guide and current author calibration take precedence over
Deslop's general prescriptions. Preserve useful signposting, meaningful repetition,
expressive language, justified uncertainty and genuine technical terms. A contrast
can explain a distinction; a qualifier can bound a claim. Neither is a defect merely
because a pattern matched. Keep quotations faithful, even when they contain a tell.

Use the existing contract. For a lint-derived finding, cite its `Deslop.RuleName`,
quote the exact passage and explain the reader cost or violated house rule. Mark
presentation preferences as `editorial_judgment`; reserve `defect` for demonstrated
problems. Deduplicate overlapping Deslop, ai-tells and other lint reports. Do not
turn lint severity or alert counts into review priority or publication approval.

If lint did not run or styles were unavailable, report that limitation. Manual
inspection can continue, but must not be described as a completed Deslop lint pass.

## Additional review safeguards

Adapted from [bdouble/anti-slop's contrast review](https://github.com/bdouble/anti-slop/blob/9673a17dd3570df2b1acbc8cf205cec9f2312540/skills/anti-slop/references/negative-parallelism.md)
and [edit-fidelity checks](https://github.com/bdouble/anti-slop/blob/9673a17dd3570df2b1acbc8cf205cec9f2312540/skills/anti-slop/SKILL.md):

- Before flagging a contrast, identify the misconception or distinction it addresses.
  Check whether deleting either half loses that explanation. Do not assume what the
  reader believes; support that inference from the text or audience brief. Keep
  useful contrasts without a one-per-draft quota.
- When validating suggested wording, compare facts in both directions. Identify
  added or lost names, numbers, dates, quotations, uncertainty and scope. A cleaner
  sentence that changes a claim is not an acceptable style fix. Never invent a
  measurement to replace vague prose; request evidence or retain the uncertainty.

Adapted from [addyosmani/clarity](https://github.com/addyosmani/clarity/blob/e27ceeff60368cf6966b4ea00a5b9b36418ee9a0/references/edit.md)
(MIT, `references/edit.md` and `references/review.md`):

- **Flatten test** (`requirements-reviewer`, `style-reviewer`): restate a punchy or
  formulaic sentence without its cadence. If nothing specific survives, the rhythm
  was doing a missing argument's work; flag it as a defect or `ask_author`, not as a
  mere phrasing tic.
- **Relation test** (`requirements-reviewer`): restate an implied logical jump between
  adjacent sentences using `because`, `although`, `when`, `if`, `which` or `so`. If
  doing so forces you to invent a relation the draft did not supply, flag the missing
  link.
- **Specific-looking vagueness** (`evidence-reviewer`, `style-reviewer`): watch for
  passages with the grammar of an example and the content of an abstraction (for
  instance, "a package once caused a security problem"). Return `kind: "ask_author"`
  with the exact missing detail in `author_decision` and a cut or plain fallback in
  `proposed_action`; never fabricate the missing example.

[better-text's clutter tables](https://github.com/RobLincolne/claude-better-text-skill/blob/22f131ee803d33f8c2d345ee19d923092ccc09de/better-text/references/clutter.md)
and [FeedHive's pattern catalog](https://github.com/FeedHive/ai-slop-detector/blob/95d550706040191b0e75f1d89296a648bacb126e/README.md)
are optional diagnostic references for a specific passage, not additional mandatory
checklists. Do not adopt their blanket bans, automatic rewrites or numerical cut
targets. Do not import another linter, score gate or authorship-detection claim.
