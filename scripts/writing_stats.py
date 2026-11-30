#!/usr/bin/env python3
"""Deterministic writing statistics for a Markdown draft.

Signal, not a gate. Complements Vale by computing what Vale's `metric` extension
cannot: the distribution of sentence lengths, paragraph sizes and places where
the rhythm goes flat. Also reports readability grades for trend.

These measurements describe the draft; they do not establish voice quality or AI
authorship. There are no required sentence-length quotas or variation targets.
Variance in sentence and paragraph length and varied vocabulary are positives;
the prompts mark where prose has gone flat and is worth reworking.

Only body prose is measured. Front matter, headings, fenced code, HTML and Liquid
lines, tables, block quotes (other people's words and callouts), footnote
definitions and link definitions are excluded. List items count toward the
sentence totals but not toward paragraph checks, because a list is not a
paragraph.

Pure stdlib, offline, no ML. Usage:

    python writing_stats.py [options] <file.md>

Prints a JSON object to stdout.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import statistics
import sys
from dataclasses import dataclass, field

LONG_SENTENCE = 40
SHORT_SENTENCE = 8

_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = re.compile(r"^#{1,6}\s")
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_FOOTNOTE_DEF = re.compile(r"^\[\^[^\]]+\]:")
_LINK_DEF = re.compile(r"^\s*\[[^\]]+\]:\s*\S")
_RULE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
_NON_PROSE = re.compile(r"^\s*(?:<|\{%|\{\{|\||!\[)")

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


def analyze(source: str, args: argparse.Namespace) -> dict:
    blocks, excluded = parse_blocks(source)
    for b in blocks:
        b.sentences = split_sentences(b.text)
        b.lengths = [len(_WORD.findall(s)) for s in b.sentences]
        keep = [(s, n) for s, n in zip(b.sentences, b.lengths) if n > 0]
        b.sentences = [s for s, _ in keep]
        b.lengths = [n for _, n in keep]

    lengths = [n for b in blocks for n in b.lengths]
    if not lengths:
        return {"status": "empty", "excluded": excluded}

    words = sum(lengths)
    syllables = sum(_syllables(w) for b in blocks for s in b.sentences for w in _WORD.findall(s))
    n_sent = len(lengths)
    paragraphs = [b for b in blocks if b.kind == "paragraph" and b.lengths]

    # Long paragraphs.
    long_paragraphs = [
        {"line": p.line, "sentences": len(p.lengths), "words": p.words, "starts": _excerpt(p.text)}
        for p in paragraphs
        if len(p.lengths) > args.max_paragraph_sentences
    ]

    # Runs of similar-length sentences, read in order through consecutive
    # paragraphs. Lists, quotes and headings break a run.
    sentence_runs = []
    stream: list[tuple[int, str, int]] = []  # (paragraph line, sentence, length)

    def scan_stream() -> None:
        values = [n for _, _, n in stream]
        tol = args.sentence_run_tolerance
        for s, e in _runs(values, args.sentence_run_min, lambda w: max(w) - min(w) <= tol):
            sentence_runs.append({
                "line": stream[s][0],
                "sentences": e - s,
                "lengths": values[s:e],
                "starts": _excerpt(stream[s][1]),
            })

    current_segment = None
    for b in blocks:
        if b.kind != "paragraph" or b.segment != current_segment:
            scan_stream()
            stream = []
            current_segment = b.segment if b.kind == "paragraph" else None
        if b.kind == "paragraph":
            stream.extend((b.line, s, n) for s, n in zip(b.sentences, b.lengths))
    scan_stream()

    # Runs of similar-size paragraphs.
    paragraph_runs = []
    sizes = [p.words for p in paragraphs]
    ratio = args.paragraph_run_tolerance

    def similar(window: list[int]) -> bool:
        mean = sum(window) / len(window)
        return mean > 0 and (max(window) - min(window)) <= ratio * mean

    for s, e in _runs(sizes, args.paragraph_run_min, similar):
        paragraph_runs.append({
            "line": paragraphs[s].line,
            "paragraphs": e - s,
            "words": sizes[s:e],
            "sentences": [len(p.lengths) for p in paragraphs[s:e]],
            "starts": _excerpt(paragraphs[s].text),
        })

    para_sentences = [len(p.lengths) for p in paragraphs]
    tokens = [w.lower() for b in blocks for s in b.sentences for w in _WORD.findall(s)]
    return {
        "status": "ok",
        "sentences": n_sent,
        "words": words,
        "sentence_length": {
            "mean": round(words / n_sent, 1),
            "stdev": round(statistics.pstdev(lengths), 1) if n_sent > 1 else 0.0,
            "min": min(lengths),
            "max": max(lengths),
            "long_count": sum(1 for n in lengths if n > LONG_SENTENCE),
            "short_count": sum(1 for n in lengths if n <= SHORT_SENTENCE),
        },
        "paragraphs": {
            "count": len(paragraphs),
            "sentences_mean": round(statistics.mean(para_sentences), 1) if paragraphs else 0.0,
            "sentences_max": max(para_sentences, default=0),
            "words_mean": round(statistics.mean(sizes), 1) if paragraphs else 0.0,
            "words_stdev": round(statistics.pstdev(sizes), 1) if len(sizes) > 1 else 0.0,
        },
        "lexical_variety": {
            "mattr_50": mattr(tokens, 50),
            "note": "share of distinct words per 50-word window; higher is more varied",
        },
        "readability": {
            "flesch_kincaid_grade": round(0.39 * (words / n_sent) + 11.8 * (syllables / words) - 15.59, 1),
            "flesch_reading_ease": round(206.835 - 1.015 * (words / n_sent) - 84.6 * (syllables / words), 1),
        },
        "prompts": {
            "long_paragraphs": long_paragraphs,
            "similar_sentence_runs": sentence_runs,
            "similar_paragraph_runs": paragraph_runs,
        },
        "settings": {
            "max_paragraph_sentences": args.max_paragraph_sentences,
            "sentence_run_min": args.sentence_run_min,
            "sentence_run_tolerance_words": args.sentence_run_tolerance,
            "paragraph_run_min": args.paragraph_run_min,
            "paragraph_run_tolerance_ratio": args.paragraph_run_tolerance,
        },
        "excluded": excluded,
        "notes": (
            "Variance in sentence and paragraph length and varied vocabulary are "
            "positives; flattening is the failure these numbers catch. Treat each "
            "prompt as a candidate for revision: reread it aloud and rework it so the "
            "rhythm follows the thoughts, not by mechanical splitting or padding. "
            "Footnotes, quotations, code, tables and headings are excluded."
        ),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Deterministic writing statistics for a Markdown draft.")
    p.add_argument("file", type=pathlib.Path)
    p.add_argument("--max-paragraph-sentences", type=int, default=5,
                   help="flag paragraphs with more sentences than this (default 5)")
    p.add_argument("--sentence-run-min", type=int, default=4,
                   help="shortest run of similar-length sentences to flag (default 4)")
    p.add_argument("--sentence-run-tolerance", type=int, default=3,
                   help="max spread in words within a sentence run (default 3)")
    p.add_argument("--paragraph-run-min", type=int, default=4,
                   help="shortest run of similar-size paragraphs to flag (default 4)")
    p.add_argument("--paragraph-run-tolerance", type=float, default=0.2,
                   help="max word-count spread within a paragraph run, as a fraction "
                        "of the run's mean (default 0.2)")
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
