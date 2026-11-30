#!/usr/bin/env python3
"""Deterministic writing statistics for a Markdown draft.

The risk these numbers catch is flattening: sentences and paragraphs of nearly
the same size, the same clause shape or the same opening, over and over. Wide
distributions of sentence and paragraph length and varied, precise vocabulary
are strengths. Each prompt marks a stretch narrower than the author's own
published prose; revise it by consolidating related sentences into longer ones
or breaking one out for impact.

Reports, for body prose only:
  - sentence-length and paragraph-size distributions, with the coefficient of
    variation (spread relative to the mean) and histograms;
  - clause structure (simple, compound, complex, compound-complex), Strunk's
    loose sentences, sentence openers, contractions, questions and vocabulary
    variety (moving-average type-token ratio);
  - prompts for flat windows, repeated structures, successions of loose
    sentences and repeated opening words;
  - with --baseline, where the draft falls among the author's published posts.

Structure and opener labels are lexical heuristics, not a parser. Front matter,
headings, code, HTML, tables, block quotes, footnote and link definitions are
excluded; list items count toward totals but not toward rhythm or paragraphs.

Pure stdlib, offline, no ML. Usage:

    python writing_stats.py [options] <file.md>
    python writing_stats.py --baseline 'blog/_posts/2025-*.md' <file.md>
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import pathlib
import re
import statistics
import sys
from dataclasses import dataclass, field

# Prompt thresholds, calibrated on 30 November 2026 against the 12 posts of
# 40+ sentences published on msquinn.com in 2025-2026. Each flags a stretch
# flatter or more repetitive than about 95-99% of the author's own published
# prose. Every threshold is overridable on the command line.
SENTENCE_WINDOW = 8
SENTENCE_MIN_CV = 0.28      # published 8-sentence windows: 5th percentile 0.29
PARAGRAPH_WINDOW = 5
PARAGRAPH_MIN_CV = 0.18     # published 5-paragraph windows: 5th percentile 0.18
SIMPLE_RUN = 10             # published runs of "simple" sentences: 99th percentile 10
STRUCTURE_RUN = 4           # other structures: a run of 4 occurred once
LOOSE_RUN = 3               # three loose sentences in a row occurred once
OPENER_WINDOW = 5
OPENER_REPEATS = 4          # one word opening 4 of 5 sentences: 1% of windows

_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = re.compile(r"^#{1,6}\s")
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_FOOTNOTE_DEF = re.compile(r"^\[\^[^\]]+\]:")
_LINK_DEF = re.compile(r"^\s*\[[^\]]+\]:\s*\S")
_RULE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
_NON_PROSE = re.compile(r"^\s*(?:<|\{%|\{\{|\||!\[|:::)")

_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’]*")
_VOWEL_RUN = re.compile(r"[aeiouy]+", re.IGNORECASE)
# A sentence ends at . ! or ?, optionally followed by closing quotes or brackets,
# then whitespace and an opening that can start a sentence.
_BOUNDARY = re.compile(r"(?<=[.!?])[\"'”’)\]]*\s+(?=[\"'“‘(\[]?[A-Z0-9])")
_ABBREVIATIONS = (
    "e.g.", "i.e.", "etc.", "vs.", "cf.", "al.", "Dr.", "Mr.", "Mrs.", "Ms.",
    "St.", "Jr.", "Sr.", "No.", "Fig.", "U.S.", "U.K.", "a.m.", "p.m.",
)
_PLACEHOLDER = "⁣"  # invisible separator; never appears in drafts


@dataclass
class Block:
    kind: str  # "paragraph" or "list"
    line: int  # 1-based first line in the source file
    text: str
    segment: int = 0  # increments at any non-prose interruption
    sentences: list[str] = field(default_factory=list)
    lengths: list[int] = field(default_factory=list)

    @property
    def words(self) -> int:
        return sum(self.lengths)


def _clean_inline(text: str) -> str:
    text = re.sub(r"\[\^[^\]]+\]", "", text)  # footnote references
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)  # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # links keep their text
    text = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", text)  # reference links
    text = re.sub(r"`[^`]+`", "code", text)  # inline code counts as one word
    text = re.sub(r"<[^>]+>", " ", text)  # inline HTML
    text = re.sub(r"[*_]{1,3}(?=\S)|(?<=\S)[*_]{1,3}", "", text)  # emphasis
    return re.sub(r"\s+", " ", text).strip()


def parse_blocks(source: str) -> tuple[list[Block], dict[str, int]]:
    """Split Markdown into prose blocks, counting what was excluded."""
    lines = source.split("\n")
    excluded = {"footnote_lines": 0, "quote_lines": 0, "code_lines": 0, "other_lines": 0}
    blocks: list[Block] = []
    current: list[str] = []
    current_kind = ""
    current_line = 0
    segment = 0
    i = 0

    def flush() -> None:
        nonlocal current, current_kind
        if current:
            blocks.append(Block(current_kind, current_line, _clean_inline(" ".join(current)), segment))
        current, current_kind = [], ""

    def interrupt() -> None:
        nonlocal segment
        flush()
        segment += 1

    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() in ("---", "..."):
                excluded["other_lines"] += j + 1
                i = j + 1
                break

    in_fence = False
    in_footnote = False
    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        lineno = i + 1
        i += 1

        if _FENCE.match(raw):
            interrupt()
            in_fence = not in_fence
            excluded["code_lines"] += 1
            continue
        if in_fence:
            excluded["code_lines"] += 1
            continue
        if in_footnote:
            if not stripped or raw.startswith(("    ", "\t")):
                excluded["footnote_lines"] += 1 if stripped else 0
                continue
            in_footnote = False
        if not stripped:
            flush()
            continue
        if _FOOTNOTE_DEF.match(stripped):
            interrupt()
            in_footnote = True
            excluded["footnote_lines"] += 1
            continue
        if stripped.startswith(">"):
            interrupt()
            excluded["quote_lines"] += 1
            continue
        if (
            _HEADING.match(stripped)
            or _LINK_DEF.match(stripped)
            or _RULE.match(stripped)
            or _NON_PROSE.match(stripped)
        ):
            interrupt()
            excluded["other_lines"] += 1
            continue
        if _LIST_ITEM.match(raw):
            interrupt()
            current_kind, current_line = "list", lineno
            current = [_LIST_ITEM.sub("", raw, count=1)]
            continue
        if not current:
            current_kind, current_line = "paragraph", lineno
        current.append(stripped)
    flush()
    return [b for b in blocks if b.text], excluded


def split_sentences(text: str) -> list[str]:
    protected = text
    for abbr in _ABBREVIATIONS:
        protected = protected.replace(abbr, abbr.replace(".", _PLACEHOLDER))
    # Initials such as "J. R. R. Tolkien" or "Andrej K. Smith".
    protected = re.sub(r"\b([A-Z])\.(?=\s+[A-Z])", r"\1" + _PLACEHOLDER, protected)
    parts = _BOUNDARY.split(protected)
    return [p.replace(_PLACEHOLDER, ".").strip() for p in parts if p.strip()]


def _syllables(word: str) -> int:
    """Rough syllable count (heuristic, good enough for grade-level trend)."""
    w = word.lower().strip("'’")
    if not w:
        return 0
    count = len(_VOWEL_RUN.findall(w))
    if w.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)


def _excerpt(text: str, words: int = 10) -> str:
    tokens = text.split()
    return " ".join(tokens[:words]) + (" …" if len(tokens) > words else "")


def _runs(values: list[int], min_len: int, fits) -> list[tuple[int, int]]:
    """Maximal [start, end) runs of at least min_len items where fits(window) holds."""
    found: list[tuple[int, int]] = []
    start = 0
    while start + min_len <= len(values):
        end = start + min_len
        if not fits(values[start:end]):
            start += 1
            continue
        while end < len(values) and fits(values[start : end + 1]):
            end += 1
        found.append((start, end))
        start = end
    return found


def mattr(tokens: list[str], window: int) -> float:
    """Moving-average type-token ratio: mean share of distinct words per window."""
    if not tokens:
        return 0.0
    if len(tokens) <= window:
        return round(len(set(tokens)) / len(tokens), 3)
    counts: dict[str, int] = {}
    for w in tokens[:window]:
        counts[w] = counts.get(w, 0) + 1
    total = len(counts)
    for i in range(window, len(tokens)):
        out, new = tokens[i - window], tokens[i]
        counts[out] -= 1
        if counts[out] == 0:
            del counts[out]
        counts[new] = counts.get(new, 0) + 1
        total += len(counts)
    return round(total / (len(tokens) - window + 1) / window, 3)


# --- Sentence features -----------------------------------------------------
#
# These are lexical heuristics, not a parser. They are good enough to show
# where a passage keeps reusing one shape; they will misclassify individual
# sentences. Read the flagged passage, not the label.

_PRONOUN_SUBJECTS = {
    "i", "we", "you", "he", "she", "it", "they", "this", "that", "these", "those",
    "there", "here", "one", "someone", "everyone", "nobody", "nothing", "everything",
}
_DETERMINERS = {
    "the", "a", "an", "my", "our", "your", "their", "his", "her", "its", "each",
    "every", "some", "many", "most", "few", "all", "no", "both", "any",
}
_TRANSITIONS = {
    "but", "and", "so", "yet", "still", "however", "instead", "also", "then", "now",
    "thus", "therefore", "meanwhile", "besides", "moreover", "otherwise", "or", "nor",
    "even", "only", "again", "indeed", "of",
}
_SUBORDINATORS = {
    "because", "although", "though", "whereas", "unless", "whenever", "wherever",
    "while", "if", "when", "where", "until", "which", "who", "whom", "whose",
}
_OPENING_SUBORDINATORS = _SUBORDINATORS | {"after", "before", "since", "once", "as"}
_PREPOSITIONS = {
    "in", "on", "at", "for", "with", "by", "from", "during", "under", "over",
    "through", "without", "within", "across", "between", "among", "despite", "like",
    "unlike", "into", "inside", "outside", "beyond", "against", "toward", "towards",
    "around", "about", "per", "until",
}
_QUESTION_WORDS = {"what", "why", "how", "who", "which", "where", "when", "whose", "whom"}
_SUBJECT_LIKE = _PRONOUN_SUBJECTS | _DETERMINERS

_COORD_JOIN = re.compile(r",\s+(and|but|or|so|yet|nor)\s+([A-Za-z’']+)")
_LOOSE_JOIN = re.compile(r",\s+(and|but|who|which|when|where|while)\s+")
_CONTRACTION = re.compile(
    r"\b[A-Za-z]+(?:n['’]t|['’](?:re|ve|ll|d|m))\b"
    r"|\b(?:it|that|there|here|what|who|let|he|she|where|how|everyone|nobody|something)['’]s\b",
    re.IGNORECASE,
)
STRUCTURES = ("simple", "compound", "complex", "compound-complex")
OPENERS = ("subject", "transition", "subordinate", "prepositional", "adverb",
           "verbal", "question", "other")


@dataclass
class Sentence:
    text: str
    words: list[str]
    line: int
    segment: int

    @property
    def length(self) -> int:
        return len(self.words)


def _first_word(sentence: Sentence) -> str:
    return sentence.words[0].lower().strip("'’") if sentence.words else ""


def structure(s: Sentence) -> str:
    """Classify clause structure from coordinators, semicolons and subordinators."""
    lowered = [w.lower() for w in s.words]
    coord = s.text.count(";")
    for m in _COORD_JOIN.finditer(s.text):
        nxt = m.group(2)
        if nxt.lower() in _SUBJECT_LIKE or nxt[:1].isupper():
            coord += 1
    sub = 0
    for i, w in enumerate(lowered):
        if w not in _SUBORDINATORS:
            continue
        if i == 0 and s.text.rstrip().endswith("?"):
            continue  # an opening question word, not a clause marker
        sub += 1
    if coord and sub:
        return "compound-complex"
    if coord:
        return "compound"
    if sub:
        return "complex"
    return "simple"


def is_loose(s: Sentence) -> bool:
    """Strunk's loose sentence: two co-ordinate clauses, the second introduced by
    a conjunction or relative ("..., and ...", "..., which ...")."""
    joins = list(_LOOSE_JOIN.finditer(s.text))
    if len(joins) != 1 or ";" in s.text:
        return False
    before = _WORD.findall(s.text[: joins[0].start()])
    after = _WORD.findall(s.text[joins[0].end():])
    return len(before) >= 4 and len(after) >= 4


def opener(s: Sentence) -> str:
    w = _first_word(s)
    if s.text.rstrip().endswith("?") and w in _QUESTION_WORDS | {"is", "are", "do", "does", "can", "could", "would", "should", "will", "did", "was", "were", "have", "has"}:
        return "question"
    if w in _OPENING_SUBORDINATORS:
        return "subordinate"
    if w in _TRANSITIONS:
        return "transition"
    if w in _PREPOSITIONS:
        return "prepositional"
    if w in _SUBJECT_LIKE:
        return "subject"
    if w == "to" or w.endswith("ing"):
        return "verbal"
    if w.endswith("ly"):
        return "adverb"
    if s.words and (s.words[0][:1].isupper() or s.words[0][:1].isdigit()):
        return "subject"  # a name or a number
    return "other"


def _cv(values: list[int]) -> float:
    if len(values) < 2:
        return 0.0
    mean = statistics.mean(values)
    return statistics.pstdev(values) / mean if mean else 0.0


def _entropy(counts: dict[str, int]) -> float:
    """Shannon entropy normalized to 0-1 over the categories that could occur."""
    total = sum(counts.values())
    if total == 0 or len(counts) < 2:
        return 0.0
    h = -sum((c / total) * math.log(c / total) for c in counts.values() if c)
    return h / math.log(len(counts))


def _histogram(lengths: list[int]) -> dict[str, int]:
    edges = [(1, 5), (6, 10), (11, 15), (16, 20), (21, 30), (31, 40), (41, 10_000)]
    return {
        (f"{lo}-{hi}" if hi < 10_000 else f"{lo}+"): sum(1 for n in lengths if lo <= n <= hi)
        for lo, hi in edges
    }


def _streams(sentences: list[Sentence]) -> list[list[int]]:
    """Index lists of sentences read without interruption (same segment)."""
    streams: list[list[int]] = []
    for i, s in enumerate(sentences):
        if streams and sentences[streams[-1][-1]].segment == s.segment:
            streams[-1].append(i)
        else:
            streams.append([i])
    return streams


def _merge(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _flat_windows(values: list[int], window: int, max_cv: float) -> list[tuple[int, int]]:
    spans = [
        (i, i + window)
        for i in range(len(values) - window + 1)
        if _cv(values[i : i + window]) < max_cv
    ]
    return _merge(spans)


def _same_runs(labels: list[str], min_len: int, only: set[str] | None = None) -> list[tuple[int, int]]:
    runs, start = [], 0
    for i in range(1, len(labels) + 1):
        if i == len(labels) or labels[i] != labels[start]:
            if i - start >= min_len and (only is None or labels[start] in only):
                runs.append((start, i))
            start = i
    return runs


# --- Analysis --------------------------------------------------------------

def collect(source: str) -> tuple[list[Block], list[Sentence], dict[str, int]]:
    blocks, excluded = parse_blocks(source)
    sentences: list[Sentence] = []
    for b in blocks:
        kept = []
        for text in split_sentences(b.text):
            words = _WORD.findall(text)
            if words:
                kept.append(text)
                if b.kind == "paragraph":
                    sentences.append(Sentence(text, words, b.line, b.segment))
        b.sentences = kept
        b.lengths = [len(_WORD.findall(t)) for t in kept]
    return blocks, sentences, excluded


def document_metrics(source: str) -> dict:
    """The comparable, document-level measures (also used for baselines)."""
    blocks, sentences, _ = collect(source)
    paragraphs = [b for b in blocks if b.kind == "paragraph" and b.lengths]
    lengths = [s.length for s in sentences]
    n = len(sentences) or 1
    tokens = [w.lower() for s in sentences for w in s.words]
    structures = {k: 0 for k in STRUCTURES}
    openers = {k: 0 for k in OPENERS}
    for s in sentences:
        structures[structure(s)] += 1
        openers[opener(s)] += 1
    return {
        "sentence_length_cv": round(_cv(lengths), 3),
        "paragraph_words_cv": round(_cv([p.words for p in paragraphs]), 3),
        "structure_variety": round(_entropy(structures), 3),
        "opener_variety": round(_entropy(openers), 3),
        "loose_sentences_per_100": round(100 * sum(is_loose(s) for s in sentences) / n, 1),
        "contractions_per_100_sentences": round(100 * sum(len(_CONTRACTION.findall(s.text)) for s in sentences) / n, 1),
        "questions_per_100_sentences": round(100 * sum(s.text.rstrip().endswith("?") for s in sentences) / n, 1),
        "lexical_variety_mattr_50": mattr(tokens, 50),
    }


def analyze(source: str, args: argparse.Namespace) -> dict:
    blocks, sentences, excluded = collect(source)
    if not sentences:
        return {"status": "empty", "excluded": excluded}
    paragraphs = [b for b in blocks if b.kind == "paragraph" and b.lengths]
    lengths = [s.length for s in sentences]
    all_lengths = [n for b in blocks for n in b.lengths]
    words = sum(all_lengths)
    syllables = sum(_syllables(w) for b in blocks for t in b.sentences for w in _WORD.findall(t))
    n_all = len(all_lengths)
    sizes = [p.words for p in paragraphs]
    labels = [structure(s) for s in sentences]
    open_labels = [opener(s) for s in sentences]
    first_words = [_first_word(s) for s in sentences]

    def where(i: int, j: int) -> dict:
        return {"line": sentences[i].line, "starts": _excerpt(sentences[i].text)}

    prompts: dict[str, list] = {
        "flat_sentence_rhythm": [], "flat_paragraph_sizes": [],
        "repeated_structure": [], "loose_sentence_succession": [], "repeated_openers": [],
    }
    for stream in _streams(sentences):
        vals = [lengths[i] for i in stream]
        for a, b in _flat_windows(vals, args.sentence_window, args.sentence_min_cv):
            i, j = stream[a], stream[b - 1]
            prompts["flat_sentence_rhythm"].append({
                **where(i, j), "sentences": b - a, "lengths": vals[a:b],
                "cv": round(_cv(vals[a:b]), 2),
                "consider": "consolidate related sentences into a longer one, or break one out short for impact",
            })
        stream_labels = [labels[i] for i in stream]
        runs = _same_runs(stream_labels, args.simple_run, {"simple"}) + _same_runs(
            stream_labels, args.structure_run, set(STRUCTURES) - {"simple"})
        for a, b in sorted(runs):
            i = stream[a]
            prompts["repeated_structure"].append({
                **where(i, i), "sentences": b - a, "structure": labels[i],
                "consider": "recast some sentences so the structure follows the relations between ideas",
            })
        loose = ["loose" if is_loose(sentences[i]) else "-" for i in stream]
        for a, b in _same_runs(loose, args.loose_run, {"loose"}):
            i = stream[a]
            prompts["loose_sentence_succession"].append({
                **where(i, i), "sentences": b - a,
                "consider": "Strunk's Rule 14: recast some as simple sentences, semicolon pairs or periodic sentences",
            })
        fw = [first_words[i] for i in stream]
        spans = []
        w = args.opener_window
        for k in range(len(fw) - w + 1):
            window = fw[k : k + w]
            top = max(set(window), key=window.count)
            if window.count(top) >= args.opener_repeats:
                spans.append((k, k + w))
        for a, b in _merge(spans):
            i = stream[a]
            window = fw[a:b]
            prompts["repeated_openers"].append({
                **where(i, i), "sentences": b - a,
                "opening_word": max(set(window), key=window.count),
                "consider": "vary how these sentences enter the thought",
            })
    for a, b in _flat_windows(sizes, args.paragraph_window, args.paragraph_min_cv):
        prompts["flat_paragraph_sizes"].append({
            "line": paragraphs[a].line, "starts": _excerpt(paragraphs[a].text),
            "paragraphs": b - a, "words": sizes[a:b], "cv": round(_cv(sizes[a:b]), 2),
            "consider": "check each paragraph has one main idea; merge paragraphs that share one, or give a separate idea its own short paragraph",
        })

    structures = {k: labels.count(k) for k in STRUCTURES}
    openers = {k: open_labels.count(k) for k in OPENERS}
    result = {
        "status": "ok",
        "sentences": n_all,
        "words": words,
        "sentence_length": {
            "mean": round(statistics.mean(lengths), 1),
            "stdev": round(statistics.pstdev(lengths), 1) if len(lengths) > 1 else 0.0,
            "cv": round(_cv(lengths), 2),
            "min": min(lengths),
            "max": max(lengths),
            "histogram": _histogram(lengths),
        },
        "paragraphs": {
            "count": len(paragraphs),
            "words_mean": round(statistics.mean(sizes), 1) if sizes else 0.0,
            "words_cv": round(_cv(sizes), 2),
            "words_min": min(sizes, default=0),
            "words_max": max(sizes, default=0),
            "sentences_histogram": {str(k): sum(1 for p in paragraphs if len(p.lengths) == k) for k in range(1, 8)}
            | {"8+": sum(1 for p in paragraphs if len(p.lengths) >= 8)},
        },
        "variety": {
            "structures": structures,
            "openers": openers,
            **document_metrics(source),
        },
        "readability": {
            "flesch_kincaid_grade": round(0.39 * (words / n_all) + 11.8 * (syllables / words) - 15.59, 1),
            "flesch_reading_ease": round(206.835 - 1.015 * (words / n_all) - 84.6 * (syllables / words), 1),
        },
        "prompts": prompts,
        "excluded": excluded,
        "notes": (
            "Narrow distributions are the risk: sentences or paragraphs of nearly the same "
            "size, the same clause shape or the same opening, over and over. Each prompt "
            "marks such a stretch. Revise it by consolidating related sentences into longer "
            "ones or breaking one out for impact, so the rhythm follows the thought. "
            "Structure and opener labels are heuristics; read the passage, not the label."
        ),
    }
    if args.baseline:
        result["baseline"] = compare_to_baseline(result["variety"], args.baseline)
    return result


def compare_to_baseline(draft: dict, patterns: list[str]) -> dict:
    paths = sorted({p for pattern in patterns for p in glob.glob(pattern)})
    docs = [document_metrics(pathlib.Path(p).read_text(encoding="utf-8")) for p in paths]
    docs = [d for d in docs if d["sentence_length_cv"] > 0]
    if not docs:
        return {"files": 0, "error": "no baseline files with prose matched"}
    out: dict = {"files": len(docs), "metrics": {}}
    for key in docs[0]:
        values = sorted(d[key] for d in docs)
        below = sum(1 for v in values if v < draft[key])
        out["metrics"][key] = {
            "draft": draft[key],
            "baseline_median": round(statistics.median(values), 3),
            "baseline_range": [values[0], values[-1]],
            "draft_percentile": round(100 * below / len(values)),
        }
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Deterministic writing statistics for a Markdown draft.")
    p.add_argument("file", type=pathlib.Path)
    p.add_argument("--baseline", action="append", default=[], metavar="GLOB",
                   help="compare with these files, e.g. the author's published posts; repeatable")
    p.add_argument("--sentence-window", type=int, default=SENTENCE_WINDOW,
                   help=f"sentences per rhythm window (default {SENTENCE_WINDOW})")
    p.add_argument("--sentence-min-cv", type=float, default=SENTENCE_MIN_CV,
                   help=f"flag windows whose length CV is below this (default {SENTENCE_MIN_CV})")
    p.add_argument("--paragraph-window", type=int, default=PARAGRAPH_WINDOW,
                   help=f"paragraphs per size window (default {PARAGRAPH_WINDOW})")
    p.add_argument("--paragraph-min-cv", type=float, default=PARAGRAPH_MIN_CV,
                   help=f"flag windows whose word-count CV is below this (default {PARAGRAPH_MIN_CV})")
    p.add_argument("--simple-run", type=int, default=SIMPLE_RUN,
                   help=f"flag this many consecutive simple sentences (default {SIMPLE_RUN})")
    p.add_argument("--structure-run", type=int, default=STRUCTURE_RUN,
                   help=f"flag this many consecutive compound or complex sentences (default {STRUCTURE_RUN})")
    p.add_argument("--loose-run", type=int, default=LOOSE_RUN,
                   help=f"flag this many consecutive loose sentences (default {LOOSE_RUN})")
    p.add_argument("--opener-window", type=int, default=OPENER_WINDOW)
    p.add_argument("--opener-repeats", type=int, default=OPENER_REPEATS,
                   help=f"flag a word opening this many sentences in a window (default {OPENER_REPEATS})")
    return p


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv[1:])
    if not args.file.is_file():
        print(json.dumps({"status": "error", "message": f"not a file: {args.file}"}))
        return 2
    result = {"file": str(args.file)}
    result.update(analyze(args.file.read_text(encoding="utf-8"), args))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
