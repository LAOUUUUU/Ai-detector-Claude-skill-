#!/usr/bin/env python3
"""Deterministic pre-scan for the ai-detector skill (v6).

Measures the things a language model is bad at counting by eye:

* hidden / unusual Unicode characters (zero-width, narrow no-break space,
  bidi controls, Unicode tag characters, variation selectors), with decoding
  of any payload smuggled in tag characters or variation selectors
* mixed-script homoglyph words (Cyrillic/Greek letters inside Latin words)
* provenance residue: AI ``utm_source`` tags, chatbot citation artifacts,
  chat-assistant boilerplate
* stylometrics: sentence-length spread, opening diversity, function-word
  ratio, em-dash rate, paragraph-length uniformity
* per-lab phrase tells from published 2025-2026 studies

It does NOT detect provider statistical watermarks (Google SynthID Text,
Anthropic's Claude watermark, OpenAI textGrain). Those are keyed token-level
watermarks; only the provider's detector with the secret key can test them.
The report says so explicitly.

Detection only: this script never outputs a modified copy of the input.

Usage:
    python3 scan_text.py FILE [--json]
    python3 scan_text.py - [--json]        # read stdin
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import unicodedata

__version__ = "6.0.0"

# --------------------------------------------------------------------------
# Hidden / unusual characters
# --------------------------------------------------------------------------

_CATEGORIES: list[tuple[str, list[tuple[int, int]]]] = [
    (
        "zero-width",
        [(0x200B, 0x200D), (0x2060, 0x2060), (0xFEFF, 0xFEFF), (0x180E, 0x180E)],
    ),
    (
        "unusual-space",
        [
            (0x00A0, 0x00A0),
            (0x202F, 0x202F),
            (0x2000, 0x200A),
            (0x205F, 0x205F),
            (0x3000, 0x3000),
        ],
    ),
    ("soft-hyphen", [(0x00AD, 0x00AD)]),
    (
        "bidi-control",
        [(0x200E, 0x200F), (0x202A, 0x202E), (0x2066, 0x2069), (0x061C, 0x061C)],
    ),
    ("tag-character", [(0xE0000, 0xE007F)]),
    ("variation-selector", [(0xFE00, 0xFE0F), (0xE0100, 0xE01EF)]),
]

_CATEGORY_NOTES = {
    "zero-width": "Invisible joiner/space. Used to fingerprint or watermark text and to break detector tokenisation.",
    "unusual-space": "Looks like a space but is a different code point (e.g. U+202F narrow no-break space, reported in some 2025 ChatGPT o3/o4-mini output; OpenAI never confirmed it as a watermark). Also produced by French typography, Word and some keyboards.",
    "soft-hyphen": "Invisible unless a line breaks there. Sometimes injected to split words and confuse detectors.",
    "bidi-control": "Reorders displayed text. Rare in normal prose; used in spoofing.",
    "tag-character": "Unicode tag block (U+E0000-E007F). Invisible; can carry a hidden ASCII message (ASCII smuggling).",
    "variation-selector": "Outside emoji, runs of these can encode hidden bytes (emoji/variation-selector smuggling).",
}


def _category(cp: int) -> str | None:
    for name, ranges in _CATEGORIES:
        for lo, hi in ranges:
            if lo <= cp <= hi:
                return name
    return None


def _is_emojiish(ch: str) -> bool:
    if not ch:
        return False
    cp = ord(ch)
    return (
        unicodedata.category(ch) == "So"
        or 0x1F000 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or 0x2190 <= cp <= 0x21FF
    )


def find_hidden_chars(text: str) -> list[dict]:
    """Return one entry per distinct hidden/unusual code point found."""
    counts: dict[int, int] = {}
    first_pos: dict[int, int] = {}
    for i, ch in enumerate(text):
        cp = ord(ch)
        cat = _category(cp)
        if cat is None:
            continue
        if cp == 0xFEFF and i == 0:
            continue  # byte-order mark at file start is normal
        prev = text[i - 1] if i > 0 else ""
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if cp in (0xFE0E, 0xFE0F) and _is_emojiish(prev):
            continue  # ordinary emoji presentation selector
        if cp == 0x200D and _is_emojiish(prev) and (_is_emojiish(nxt) or nxt == ""):
            continue  # emoji ZWJ sequence
        counts[cp] = counts.get(cp, 0) + 1
        first_pos.setdefault(cp, i)
    out = []
    for cp in sorted(counts, key=lambda c: first_pos[c]):
        cat = _category(cp)
        out.append(
            {
                "codepoint": f"U+{cp:04X}",
                "name": unicodedata.name(chr(cp), "UNNAMED"),
                "category": cat,
                "count": counts[cp],
                "first_index": first_pos[cp],
                "note": _CATEGORY_NOTES[cat],
            }
        )
    return out


def decode_tag_payload(text: str) -> str:
    """Decode an ASCII message hidden in Unicode tag characters."""
    return "".join(
        chr(ord(ch) - 0xE0000) for ch in text if 0xE0020 <= ord(ch) <= 0xE007E
    )


def _vs_byte(cp: int) -> int | None:
    if 0xFE00 <= cp <= 0xFE0F:
        return cp - 0xFE00
    if 0xE0100 <= cp <= 0xE01EF:
        return cp - 0xE0100 + 16
    return None


def decode_variation_selector_payload(text: str) -> str:
    """Decode bytes hidden as runs of variation selectors.

    A single FE0E/FE0F after a character is ordinary emoji presentation and
    is ignored; runs of two or more selectors are decoded as bytes.
    """
    payloads: list[bytes] = []
    run: list[int] = []
    for ch in text + "\0":
        b = _vs_byte(ord(ch))
        if b is not None:
            run.append(b)
            continue
        if len(run) >= 2:
            payloads.append(bytes(run))
        run = []
    return "".join(p.decode("utf-8", errors="replace") for p in payloads)


# --------------------------------------------------------------------------
# Homoglyphs
# --------------------------------------------------------------------------

_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)


def _script(ch: str) -> str | None:
    name = unicodedata.name(ch, "")
    for s in ("LATIN", "CYRILLIC", "GREEK"):
        if name.startswith(s):
            return s
    return None


def find_homoglyphs(text: str) -> list[dict]:
    """Words mixing Latin with Cyrillic/Greek letters (look-alike substitution)."""
    hits = []
    for m in _WORD_RE.finditer(text):
        scripts = {_script(c) for c in m.group(0)} - {None}
        if "LATIN" in scripts and scripts & {"CYRILLIC", "GREEK"}:
            hits.append(
                {"word": m.group(0), "index": m.start(), "scripts": sorted(scripts)}
            )
    return hits


# --------------------------------------------------------------------------
# Provenance residue
# --------------------------------------------------------------------------

_AI_UTM = re.compile(
    r"utm_source=(chatgpt\.com|openai[\w.]*|perplexity[\w.]*|copilot(?:\.com|\.microsoft\.com)?|"
    r"gemini[\w.]*|claude(?:\.ai)?|grok[\w.]*|deepseek[\w.]*|you\.com|meta\.ai)",
    re.IGNORECASE,
)

_CITATION_ARTIFACTS = [
    re.compile(r":?contentReference\[oaicite:\d+\](?:\{index=\d+\})?"),
    re.compile(r"\boaicite\b"),
    re.compile(r"cite(?:turn\d+(?:search|news|view|fetch|file|image)\d+)+"),
    re.compile(r"\bturn\d+(?:search|news|view|fetch|file)\d+\b"),
    re.compile(r"\u3010\d+(?::\d+)?\u2020[^\u3011]{0,40}\u3011"),
]

_RESIDUE = [
    r"\bas an ai(?: language)? model\b",
    r"\bcertainly[!,]\s*here(?:'s| is| are)\b",
    r"\bi hope this helps\b",
    r"\bwould you like me to\b",
    r"\b(?:as of )?my (?:knowledge|training) cut-?off\b",
    r"\bknowledge cut-?off\b",
    r"\blet me know if you(?:'d| would) like\b",
    r"\bhere(?:'s| is) (?:a|the) (?:revised|polished|refined|improved) version\b",
    r"\bi (?:can't|cannot) browse the (?:internet|web)\b",
]
_RESIDUE_RE = [re.compile(p, re.IGNORECASE) for p in _RESIDUE]


def find_provenance(text: str) -> list[dict]:
    hits: list[dict] = []
    for m in _AI_UTM.finditer(text):
        hits.append({"type": "ai-utm-source", "match": m.group(0), "index": m.start()})
    seen: set[int] = set()
    for rx in _CITATION_ARTIFACTS:
        for m in rx.finditer(text):
            if any(s <= m.start() < s + 40 for s in seen):
                continue
            seen.add(m.start())
            hits.append(
                {
                    "type": "chatbot-citation-artifact",
                    "match": m.group(0),
                    "index": m.start(),
                }
            )
    for rx in _RESIDUE_RE:
        for m in rx.finditer(text):
            hits.append(
                {"type": "chatbot-residue", "match": m.group(0), "index": m.start()}
            )
    hits.sort(key=lambda h: h["index"])
    return hits


# --------------------------------------------------------------------------
# Stylometrics
# --------------------------------------------------------------------------

_ABBREV = {
    "mr",
    "mrs",
    "ms",
    "dr",
    "prof",
    "sr",
    "jr",
    "st",
    "vs",
    "etc",
    "e.g",
    "i.e",
    "inc",
    "ltd",
    "co",
    "no",
    "fig",
    "approx",
    "u.s",
    "a.m",
    "p.m",
}
_FUNCTION_WORDS = {
    "the",
    "of",
    "and",
    "to",
    "in",
    "a",
    "that",
    "it",
    "for",
    "with",
    "as",
    "but",
    "by",
    "on",
    "at",
    "from",
    "is",
    "was",
    "be",
    "this",
}


def _sentences(text: str) -> list[str]:
    flat = " ".join(text.split())
    if not flat:
        return []
    parts = re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])", flat)
    merged: list[str] = []
    for p in parts:
        if merged:
            last_word = (
                merged[-1].rstrip(".").split()[-1].lower() if merged[-1].split() else ""
            )
            if last_word.rstrip(".") in _ABBREV:
                merged[-1] = merged[-1] + " " + p
                continue
        merged.append(p)
    return [s for s in merged if s.strip()]


def _sd(xs: list[float]) -> float:
    return statistics.pstdev(xs) if len(xs) > 1 else 0.0


def stylometrics(text: str) -> dict:
    words = text.split()
    n_words = len(words)
    sents = _sentences(text)
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    sent_lens = [len(s.split()) for s in sents]
    openings = [re.sub(r"[^\w']", "", s.split()[0]).lower() for s in sents if s.split()]
    alpha = [w for w in (re.sub(r"[^\w']", "", w).lower() for w in words) if w]
    fw = sum(1 for w in alpha if w in _FUNCTION_WORDS)
    para_lens = [len(_sentences(p)) for p in paras]
    para_mean = statistics.mean(para_lens) if para_lens else 0.0
    em = text.count("\u2014")
    per_k = lambda c: round(c / n_words * 1000, 3) if n_words else 0.0
    return {
        "words": n_words,
        "sentences": len(sents),
        "paragraphs": len(paras),
        "sentence_length_mean": round(statistics.mean(sent_lens), 2)
        if sent_lens
        else 0.0,
        "sentence_length_sd": round(_sd(sent_lens), 2),
        "opening_diversity": round(len(set(openings)) / len(openings), 3)
        if openings
        else 0.0,
        "function_word_ratio": round(fw / len(alpha), 3) if alpha else 0.0,
        "paragraph_length_cv": round(_sd(para_lens) / para_mean, 3)
        if para_mean
        else 0.0,
        "em_dashes_per_1000": per_k(em),
        "semicolons_per_1000": per_k(text.count(";")),
        "parentheses_per_1000": per_k(text.count("(")),
        "commas_per_1000": per_k(text.count(",")),
        "curly_quotes": sum(text.count(c) for c in "\u201c\u201d\u2018\u2019"),
        "straight_quotes": text.count('"') + text.count("'"),
    }


# --------------------------------------------------------------------------
# Per-lab phrase tells (sourced; see docs/research-2026-12.md)
# --------------------------------------------------------------------------
# Every list is weak evidence on its own. Tells drift with each model release
# (Graphite 2026: ~65% of tells are unique to one model family).

LAB_TELLS: dict[str, dict] = {
    "openai": {
        "source": "Sun et al. 2025 (arXiv 2502.12150); Graphite via VentureBeat/Inc, Sep-Oct 2026",
        "phrases": [
            r"\bdoes not establish\b",
            r"\bnot necessarily\b",
            r"^\s*certainly\b",
            r"\bbelow is\b",
            r"\boverall,",
            r"\bhere's the thing\b",
            r"\blet's break (?:it|this) down\b",
        ],
    },
    "anthropic": {
        "source": "Graphite via VentureBeat/Inc/Gizmodo, Sep-Oct 2026 (Opus 5/5.5); Sun et al. 2025",
        "phrases": [
            r"\bthis matters\b",
            r"\bwhy [\w\s-]{1,30}? matters\b",
            r"\blooking ahead\b",
            r"\badds another layer\b",
            r"\bwhat comes next\b",
            r"\bin practice\b",
            r"\bis more than (?:a|an|just) [\w-]+,? it\b",
            r"\brather than simply\b",
            r"\bdependable\b",
            r"\bquietly\b",
            r"\bis genuinely\b",
            r"\bis especially helpful\b",
            r"\bcan help you\b",
            r"\baccording to the (?:text|passage|document|article)\b",
        ],
    },
    "google": {
        "source": "Sun et al. 2025 (Gemma phrases, Gemini italics); Desai et al. 2026 (arXiv 2611.26216)",
        "phrases": [
            r"\blet me\b",
            r"\bknow if\b",
            r"\bhere are (?:some|a few) key\b",
            r"\bhere's a breakdown\b",
            r"(?<![*\w])\*[^*\s][^*\n]{0,40}[^*\s]\*(?![*\w])",
        ],
    },
    "meta": {
        "source": "Sun et al. 2025 (Llama); Freeburg 2026 (Llama ~0 em-dashes)",
        "phrases": [r"\bincluding\b"],
    },
    "deepseek": {
        "source": "Ko et al. 2026 (arXiv 2610.19583): style closest to GPT; no published phrase list",
        "phrases": [],
    },
    "xai": {
        "source": "No published phrase-level tells found as of Dec 2026",
        "phrases": [],
    },
    "moonshot_zhipu_minimax": {
        "source": "Ko et al. 2026; Desai et al. 2026: often attributed to Claude (reported distillation)",
        "phrases": [],
    },
}


def lab_tells(text: str) -> dict:
    n_words = len(text.split()) or 1
    out = {}
    for lab, spec in LAB_TELLS.items():
        hits = []
        for pat in spec["phrases"]:
            c = len(re.findall(pat, text, flags=re.IGNORECASE | re.MULTILINE))
            if c:
                hits.append({"pattern": pat, "count": c})
        total = sum(h["count"] for h in hits)
        out[lab] = {
            "hits": hits,
            "per_1000_words": round(total / n_words * 1000, 2),
            "source": spec["source"],
        }
    return out


# --------------------------------------------------------------------------
# Watermark summary + full scan
# --------------------------------------------------------------------------

PROVIDER_WATERMARKS = [
    "Google SynthID Text (Gemini): keyed token-level; needs Google's key and detector",
    "Anthropic Claude watermark (SynthID-Text based, models after 2 Aug 2026): detection API in private preview",
    "OpenAI textGrain (ChatGPT/Codex in the EU from Oct 2026, API opt-in): detector limited to approved researchers",
]


def scan(text: str) -> dict:
    hidden = find_hidden_chars(text)
    tag = decode_tag_payload(text)
    vs = decode_variation_selector_payload(text)
    homo = find_homoglyphs(text)
    char_marks = bool(hidden or tag or vs or homo)
    return {
        "scanner_version": __version__,
        "words": len(text.split()),
        "hidden_chars": hidden,
        "tag_payload": tag,
        "variation_selector_payload": vs,
        "homoglyphs": homo,
        "provenance": find_provenance(text),
        "stylometrics": stylometrics(text),
        "lab_tells": lab_tells(text),
        "watermark": {
            "character_level_marks_found": char_marks,
            "statistical_watermark_checkable": False,
            "provider_watermarks": PROVIDER_WATERMARKS,
            "notes": [
                "Character-level marks show the text passed through some tool; they do not prove AI authorship and can come from editors, keyboards or copy-paste.",
                "Provider watermarks hide in word choice, not characters. They cannot be confirmed or ruled out without the provider's key.",
                "A missing watermark never proves human authorship: other models, short or factual text, translation and heavy edits all weaken or lack one.",
            ],
        },
    }


def _human(rep: dict) -> str:
    lines = [
        f"AI-detector pre-scan v{rep['scanner_version']} - {rep['words']} words",
        "",
    ]
    lines.append("## Watermark & hidden characters")
    if rep["hidden_chars"]:
        for h in rep["hidden_chars"]:
            lines.append(
                f"- {h['codepoint']} {h['name']} x{h['count']} ({h['category']})"
            )
    else:
        lines.append("- No hidden or unusual characters.")
    if rep["tag_payload"]:
        lines.append(f"- Hidden tag-character message: {rep['tag_payload']!r}")
    if rep["variation_selector_payload"]:
        lines.append(
            f"- Hidden variation-selector message: {rep['variation_selector_payload']!r}"
        )
    for h in rep["homoglyphs"]:
        lines.append(f"- Mixed-script word: {h['word']!r} ({'/'.join(h['scripts'])})")
    lines.append(
        "- Statistical provider watermarks: NOT checkable here (need provider key)."
    )
    lines.append("")
    lines.append("## Provenance residue")
    if rep["provenance"]:
        for p in rep["provenance"]:
            lines.append(f"- {p['type']}: {p['match']!r}")
    else:
        lines.append("- None found.")
    lines.append("")
    lines.append("## Stylometrics")
    for k, v in rep["stylometrics"].items():
        lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## Lab phrase tells (weak evidence)")
    for lab, r in rep["lab_tells"].items():
        if r["hits"]:
            lines.append(
                f"- {lab}: {r['per_1000_words']}/1000 words ({len(r['hits'])} patterns)"
            )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="AI-detector deterministic pre-scan (detection only)."
    )
    ap.add_argument("path", help="text file to scan, or - for stdin")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    if args.path == "-":
        text = sys.stdin.read()
    else:
        with open(args.path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    rep = scan(text)
    sys.stdout.write(
        json.dumps(rep, ensure_ascii=False, indent=2) + "\n"
        if args.json
        else _human(rep)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
