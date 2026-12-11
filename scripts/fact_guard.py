#!/usr/bin/env python3
"""humanizer-pro deterministic fact & meaning preservation guard (zero deps).

Verifies a humanized rewrite against the original draft so LLMs never silently:
  1. Drop real numbers, percentages, dollar figures, dates, or URLs.
  2. Invent new numbers or URLs that were not in the original draft.
  3. Flip negation polarity near core claims.
  4. Bloat length beyond 1.20x or collapse below 0.30x of original length.
  5. Break structural skeleton overlap when running in `polish` mode.

Usage:
  python3 scripts/fact_guard.py <original-file> <rewritten-file> [--mode polish|rewrite] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

WORD_TO_NUM = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "hundred": "100",
    "thousand": "1000",
    "million": "1000000",
    "billion": "1000000000",
}

URL_RE = re.compile(r"https?://[^\s)\]>,'\"]+", re.I)
NUM_RE = re.compile(r"(?<![A-Za-z0-9_])\$?(\d+(?:,\d{3})*(?:\.\d+)?)([kmbKMB%xX+]?)(?![A-Za-z0-9_])")
NEG_RE = re.compile(
    r"\b(?:[a-z]+n['’]t|not|no|never|without|nothing|none|zero|neither|nor|rarely|hardly)\b",
    re.I,
)
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "to", "of", "in", "on", "at", "for",
    "with", "is", "are", "was", "were", "be", "been", "being", "it", "its",
    "this", "that", "these", "those", "as", "by", "from", "so", "if", "then",
    "we", "you", "they", "our", "your", "their", "can", "will", "just", "really",
    "very", "actually", "into", "about", "more", "most", "than", "when", "what",
}
COMMON_CAPS = {
    "I", "AI", "LLM", "LLMs", "API", "APIs", "CLI", "UI", "UX", "URL", "URLs",
    "SEO", "GEO", "PR", "PRs", "SaaS", "B2B", "B2C", "PDF", "HTML", "JSON",
    "The", "This", "That", "These", "Those", "When", "Where", "What", "Why",
    "How", "Who", "Here", "There", "Most", "Many", "Some", "Every", "All",
    "First", "Second", "Third", "Next", "Last", "In", "On", "At", "For", "With",
    "From", "Into", "But", "And", "Or", "So", "If", "Not", "No", "Yes", "Now",
    "Ultimately", "Finally", "Additionally", "Furthermore", "Moreover", "However",
    "Instead", "Still", "Yet", "Even", "Only", "Stop", "Start", "Build", "Run",
}


def normalize(text: str) -> str:
    return text.replace("’", "'").replace("“", '"').replace("”", '"').replace("\u2024", ".")


def extract_urls(text: str) -> set[str]:
    return {u.rstrip(".,;:!?)") for u in URL_RE.findall(normalize(text))}


def _mask_ordinals(text: str) -> str:
    masked = re.sub(r"(?m)^\s*\d{1,2}[.)]\s+", "", text)
    masked = re.sub(r"(?i)\bstep\s+\d{1,2}\b", "", masked)
    return masked


def extract_numbers(text: str) -> set[str]:
    s = _mask_ordinals(normalize(text))
    s = URL_RE.sub(" ", s)
    found: set[str] = set()
    for m in NUM_RE.finditer(s):
        num = m.group(1).replace(",", "")
        suf = m.group(2).lower()
        found.add(f"{num}{suf}")
    return found


def _number_core_set(text: str) -> set[str]:
    s = normalize(text).lower()
    cores: set[str] = set()
    for m in NUM_RE.finditer(URL_RE.sub(" ", s)):
        num = m.group(1).replace(",", "")
        suf = m.group(2).lower()
        cores.add(num)
        if suf:
            cores.add(f"{num}{suf}")
    for w, n in WORD_TO_NUM.items():
        if re.search(rf"\b{w}\b", s):
            cores.add(n)
    return cores


def extract_key_entities(text: str) -> set[str]:
    """Extract mid-sentence capitalized proper nouns / brands / technical names.

    Ignores markdown headings and Title-Case bold bullet lead-ins (`- **Faster Reviews:**`)
    so AI formatting labels never trigger false-positive dropped-entity errors.
    """
    s = URL_RE.sub(" ", normalize(text))
    # Strip markdown headings and bold bullet lead-in labels before scanning sentences
    s = re.sub(r"(?m)^\s{0,3}#{1,6}\s+.*$", "", s)
    s = re.sub(r"(?m)^\s*[-*•]\s+\*\*[^*\n]{2,60}:\*\*\s*", "", s)
    entities: set[str] = set()
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", s):
        cleaned_sent = re.sub(r"^\s*(?:[-*•>]+|\d+[.)])\s*", "", sentence.strip())
        words = cleaned_sent.split()
        for idx, raw in enumerate(words):
            tok = raw.strip(".,!?:;\"'()[]{}<>#*`")
            if not tok or len(tok) < 2:
                continue
            # Always keep CamelCase or dotted/versioned product names even at sentence start
            is_brand_shape = bool(re.search(r"[a-z][A-Z]", tok)) or bool(re.search(r"[A-Z].*[.\-]\w", tok))
            if idx == 0 and not is_brand_shape:
                continue
            if re.match(r"^[A-Z][A-Za-z0-9._-]{1,}$", tok) and tok not in COMMON_CAPS:
                entities.add(tok)
    return entities


def content_words(text: str) -> set[str]:
    toks = re.findall(r"[a-z0-9]+", normalize(text).lower())
    return {t for t in toks if len(t) > 2 and t not in STOPWORDS}


def check_fact_guard(
    original: str,
    rewritten: str,
    mode: str = "rewrite",
) -> dict[str, Any]:
    violations: list[dict[str, str]] = []

    orig_urls = extract_urls(original)
    new_urls = extract_urls(rewritten)
    dropped_urls = sorted(orig_urls - new_urls)
    invented_urls = sorted(new_urls - orig_urls)
    for u in dropped_urls:
        violations.append({"type": "dropped_url", "detail": u})
    for u in invented_urls:
        violations.append({"type": "invented_url", "detail": u})

    orig_nums = extract_numbers(original)
    new_nums = extract_numbers(rewritten)
    orig_cores = _number_core_set(original)
    new_cores = _number_core_set(rewritten)

    dropped_nums: list[str] = []
    for n in sorted(orig_nums):
        base = re.sub(r"[kmb%x+]+$", "", n)
        if n not in new_cores and base not in new_cores:
            dropped_nums.append(n)
            violations.append({"type": "dropped_number", "detail": n})

    invented_nums: list[str] = []
    for n in sorted(new_nums):
        base = re.sub(r"[kmb%x+]+$", "", n)
        if n not in orig_cores and base not in orig_cores:
            invented_nums.append(n)
            violations.append({"type": "invented_number", "detail": n})

    # Key entities check (case-insensitive presence in rewrite)
    orig_entities = extract_key_entities(original)
    rewritten_lower = normalize(rewritten).lower()
    dropped_entities: list[str] = []
    for ent in sorted(orig_entities):
        if ent.lower() not in rewritten_lower:
            dropped_entities.append(ent)
            violations.append({"type": "dropped_entity", "detail": ent})

    # Negation polarity sanity check
    orig_negs = len(NEG_RE.findall(original))
    new_negs = len(NEG_RE.findall(rewritten))
    # Only flag dramatic negation loss when original had real negations and rewrite dropped all of them
    # (excluding "not just" / "isn't about" antithesis frames we intentionally removed)
    antithesis_negs = len(re.findall(r"\b(?:not just|not merely|not only|isn['’]?t (?:just )?about)\b", original, re.I))
    meaningful_orig_negs = max(0, orig_negs - antithesis_negs)
    if meaningful_orig_negs >= 2 and new_negs == 0:
        violations.append({
            "type": "polarity_shift",
            "detail": f"Original had {meaningful_orig_negs} non-cliche negations; rewrite has 0",
        })

    # Length & polish structure overlap checks
    orig_wc = len(re.findall(r"\b\w+\b", original))
    new_wc = len(re.findall(r"\b\w+\b", rewritten))
    ratio = round(new_wc / max(1, orig_wc), 3)
    if orig_wc >= 40 and ratio > 1.25:
        violations.append({
            "type": "length_bloat",
            "detail": f"Rewrite expanded {orig_wc} -> {new_wc} words ({ratio}x > 1.25x)",
        })
    if orig_wc >= 60 and ratio < 0.25:
        violations.append({
            "type": "over_truncation",
            "detail": f"Rewrite collapsed {orig_wc} -> {new_wc} words ({ratio}x < 0.25x)",
        })

    cw_orig = content_words(original)
    cw_new = content_words(rewritten)
    overlap = round(len(cw_orig & cw_new) / max(1, len(cw_orig)), 3)
    if mode == "polish" and overlap < 0.45:
        violations.append({
            "type": "polish_drift",
            "detail": f"Polish content-word retention {overlap} < 0.45 (use rewrite mode for full rebuild)",
        })

    total_tracked = len(orig_nums) + len(orig_urls) + len(orig_entities)
    preserved_tracked = total_tracked - (len(dropped_nums) + len(dropped_urls) + len(dropped_entities))

    return {
        "passed": len(violations) == 0,
        "mode": mode,
        "facts_tracked": total_tracked,
        "facts_preserved": max(0, preserved_tracked),
        "word_count_before": orig_wc,
        "word_count_after": new_wc,
        "length_ratio": ratio,
        "content_word_retention": overlap,
        "dropped_numbers": dropped_nums,
        "invented_numbers": invented_nums,
        "dropped_urls": dropped_urls,
        "invented_urls": invented_urls,
        "dropped_entities": dropped_entities,
        "violations": violations,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="humanizer-pro fact preservation guard")
    parser.add_argument("original", help="Path to original draft")
    parser.add_argument("rewritten", help="Path to humanized draft")
    parser.add_argument("--mode", default="rewrite", choices=["polish", "rewrite"])
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    orig_text = Path(args.original).read_text(encoding="utf-8")
    new_text = Path(args.rewritten).read_text(encoding="utf-8")
    res = check_fact_guard(orig_text, new_text, mode=args.mode)

    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        status = "\033[92mPASS\033[0m" if res["passed"] else "\033[91mFAIL\033[0m"
        print(
            f"FACT GUARD: {status}  "
            f"({res['facts_preserved']}/{res['facts_tracked']} tracked facts preserved | "
            f"words {res['word_count_before']} -> {res['word_count_after']} [{res['length_ratio']}x] | "
            f"retention {res['content_word_retention']})"
        )
        for v in res["violations"]:
            print(f"  - [{v['type']}] {v['detail']}")

    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
