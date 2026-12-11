#!/usr/bin/env python3
"""humanizer-pro deterministic local slop scorer (zero external dependencies).

Evaluates prose across 4 deterministic layers:
  1. Structural tells (Tier 1: openers, negation frames, trailing participles, recaps)
  2. Lexical tells (Tier 2: Wikipedia AI vocabulary, context-aware allowlist)
  3. Fillers & formatting (Tier 3: really/very/just/actually, em-dash density, bold-bullets, Unicode junk)
  4. Stylometrics (sentence-length burstiness SD, product-name-aware Flesch-Kincaid reading grade)

Usage:
  python3 scripts/score.py <file> [--style founder-direct|social-punchy|essay|technical-docs|my-voice]
                                  [--threshold 15] [--pretty] [--json] [--sanitize]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_BANK_PATH = SCRIPT_DIR / "patterns_bank.json"

LOOKALIKE_MAP = {
    "\u2024": ".",  # One-dot leader (e.g. CLAUDE․md)
    "\u2025": "..",
    "\u2026": "...",
    "\u00a0": " ",  # Non-breaking space
    "\u200b": "",   # Zero-width space
    "\u200c": "",   # Zero-width non-joiner
    "\u200d": "",   # Zero-width joiner
    "\ufeff": "",   # BOM
}

URL_RE = re.compile(r"https?://[^\s)\]>,'\"]+", re.I)
CODE_BLOCK_RE = re.compile(r"```[\s\S]*?```", re.M)
INLINE_CODE_RE = re.compile(r"`[^`]+`")
BARE_DOMAIN_RE = re.compile(r"\b[a-z0-9_-]+\.(?:com|io|ai|co|dev|org|net|gg|xyz|app|so)\b", re.I)
EM_DASH_RE = re.compile(r"—")
TRICOLON_RE = re.compile(r"\b[a-zA-Z]{3,}(?:\s+[a-zA-Z]{2,})?,\s+[a-zA-Z]{3,}(?:\s+[a-zA-Z]{2,})?,\s+and\s+[a-zA-Z]{3,}\b")


def sanitize_text(text: str) -> tuple[str, int]:
    """Replace invisible Unicode junk and lookalike punctuation."""
    count = 0
    out = text
    for bad, good in LOOKALIKE_MAP.items():
        hits = out.count(bad)
        if hits:
            count += hits
            out = out.replace(bad, good)
    return out, count


def strip_code(text: str) -> str:
    """Mask fenced code blocks while preserving line numbers."""
    def _blank(match: re.Match[str]) -> str:
        return "\n" * match.group(0).count("\n")

    return CODE_BLOCK_RE.sub(_blank, text)


def _count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    if w.endswith("e") and not (len(w) >= 3 and w.endswith("le") and w[-3] not in "aeiouy"):
        w = w[:-1]
    groups = re.findall(r"[aeiouy]+", w)
    return max(1, len(groups))


def _is_product_or_brand(token: str) -> bool:
    clean = token.strip(".,!?:;\"'()[]{}<>")
    if not clean or clean in ("I", "I'm", "I've", "I'll", "I'd"):
        return False
    if re.search(r"[A-Z]", clean) and (re.search(r"\d", clean) or "-" in clean or "." in clean):
        return True
    # Mid-sentence or CamelCase proper noun
    if re.search(r"[a-z][A-Z]", clean):
        return True
    return False


def compute_stylometrics(text: str) -> dict[str, Any]:
    prose = strip_code(text)
    cleaned = URL_RE.sub(" ", prose)
    cleaned = BARE_DOMAIN_RE.sub(" ", cleaned)
    cleaned = INLINE_CODE_RE.sub(" ", cleaned)

    raw_sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+|\n{2,}", cleaned)
        if s.strip()
    ]
    sentence_lengths: list[int] = []
    total_words = 0
    grade_words = 0
    grade_syllables = 0

    for seg in raw_sentences:
        seg_clean = re.sub(r"^\s*(?:[-*•>#]+|\d+[.)])\s*", "", seg).strip()
        if not seg_clean:
            continue
        toks = [t for t in seg_clean.split() if re.search(r"[a-zA-Z0-9]", t)]
        if not toks:
            continue
        sentence_lengths.append(len(toks))
        total_words += len(toks)
        for idx, tok in enumerate(toks):
            if idx > 0 and _is_product_or_brand(tok):
                continue
            alpha = re.sub(r"[^a-zA-Z']", "", tok)
            if not alpha:
                continue
            grade_words += 1
            grade_syllables += _count_syllables(alpha)

    n_sent = len(sentence_lengths)
    if n_sent == 0:
        return {
            "word_count": 0,
            "sentence_count": 0,
            "sentence_lengths": [],
            "avg_sentence_len": 0.0,
            "burstiness_sd": 0.0,
            "reading_grade": 0.0,
            "em_dash_count": 0,
            "tricolon_count": 0,
        }

    avg_len = sum(sentence_lengths) / n_sent
    variance = sum((x - avg_len) ** 2 for x in sentence_lengths) / n_sent
    sd = math.sqrt(variance)

    if grade_words > 0:
        fk_grade = 0.39 * (grade_words / n_sent) + 11.8 * (grade_syllables / grade_words) - 15.59
        fk_grade = round(max(0.0, fk_grade), 2)
    else:
        fk_grade = 0.0

    return {
        "word_count": total_words,
        "sentence_count": n_sent,
        "sentence_lengths": sentence_lengths,
        "avg_sentence_len": round(avg_len, 2),
        "burstiness_sd": round(sd, 2),
        "reading_grade": fk_grade,
        "em_dash_count": len(EM_DASH_RE.findall(prose)),
        "tricolon_count": len(TRICOLON_RE.findall(prose)),
    }


def _line_number_at(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def score_text(
    text: str,
    style: str = "founder-direct",
    bank_path: Path = DEFAULT_BANK_PATH,
) -> dict[str, Any]:
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    allowlist = set(bank.get("context_allowlists", {}).get(style, []))
    sanitized, unicode_hits = sanitize_text(text)
    prose = strip_code(sanitized)
    stylo = compute_stylometrics(sanitized)

    violations: list[dict[str, Any]] = []
    category_points = {
        "structural": 0,
        "lexical": 0,
        "filler": 0,
        "formatting": 0,
        "stylometric": 0,
    }

    if unicode_hits > 0:
        pts = min(10, unicode_hits * 3)
        category_points["formatting"] += pts
        violations.append({
            "id": "fmt-unicode-junk",
            "category": "formatting",
            "tier": 1,
            "weight": pts,
            "line": 1,
            "span": f"{unicode_hits} invisible/lookalike char(s)",
            "why": "Invisible Unicode or lookalike dot punctuation (e.g. CLAUDE․md)",
        })

    for rule in bank.get("rules", []):
        if rule["id"] in allowlist:
            continue
        flags = re.I | re.M
        matches = list(re.finditer(rule["pattern"], prose, flags))
        if not matches:
            continue
        # Cap repeated hits of the same lexical/filler rule so one word doesn't saturate alone
        per_rule_cap = 18 if rule["tier"] == 1 else 12
        accum = 0
        for m in matches:
            w = int(rule["weight"])
            if style == "social-punchy" and rule["id"] == "filler-hard-4":
                w = 5
            add = min(w, max(0, per_rule_cap - accum))
            accum += add
            category_points[rule["category"]] += add
            violations.append({
                "id": rule["id"],
                "category": rule["category"],
                "tier": int(rule["tier"]),
                "weight": w,
                "line": _line_number_at(prose, m.start()),
                "span": m.group(0).strip()[:100],
                "why": rule["why"],
            })

    # Formatting stylometric checks: em-dash density & tricolon fatigue
    words = max(1, stylo["word_count"])
    em_dashes = stylo["em_dash_count"]
    allowed_em = max(1, words // 180)
    if em_dashes > allowed_em:
        excess = em_dashes - allowed_em
        pts = min(14, excess * 4)
        category_points["formatting"] += pts
        violations.append({
            "id": "fmt-em-dash-density",
            "category": "formatting",
            "tier": 3,
            "weight": pts,
            "line": 1,
            "span": f"{em_dashes} em-dashes in {words} words",
            "why": "Excessive em-dash density (classic AI cadence)",
        })

    if stylo["tricolon_count"] >= 3 and words < 450:
        pts = min(10, stylo["tricolon_count"] * 3)
        category_points["stylometric"] += pts
        violations.append({
            "id": "stylo-tricolon-fatigue",
            "category": "stylometric",
            "tier": 3,
            "weight": pts,
            "line": 1,
            "span": f"{stylo['tricolon_count']} A, B, and C triplets",
            "why": "Repeated 3-item list rhythm (tricolon fatigue)",
        })

    # Burstiness check (only when >= 5 sentences)
    if stylo["sentence_count"] >= 5 and stylo["burstiness_sd"] < 4.0:
        pts = 10 if stylo["burstiness_sd"] < 2.8 else 6
        category_points["stylometric"] += pts
        violations.append({
            "id": "stylo-low-burstiness",
            "category": "stylometric",
            "tier": 3,
            "weight": pts,
            "line": 1,
            "span": f"SD={stylo['burstiness_sd']} words across {stylo['sentence_count']} sentences",
            "why": "Flat metronome sentence rhythm (vary short and long sentences)",
        })

    # Social-punchy reading grade nudge
    if style == "social-punchy" and stylo["reading_grade"] > 7.5 and words >= 40:
        pts = 6
        category_points["stylometric"] += pts
        violations.append({
            "id": "stylo-grade-high",
            "category": "stylometric",
            "tier": 3,
            "weight": pts,
            "line": 1,
            "span": f"Grade {stylo['reading_grade']} (target <= 6.5)",
            "why": "Reading grade too academic for social-punchy style",
        })

    raw_total = sum(category_points.values())
    # Normalize gracefully for very long articles (>500 words) while keeping short/medium punchy
    length_norm = 1.0 if words <= 450 else math.sqrt(450.0 / words)
    slop_score = min(100, round(raw_total * length_norm))

    tier_1_count = sum(1 for v in violations if v["tier"] == 1)
    if slop_score <= 15 and tier_1_count == 0:
        verdict = "CLEAN"
        recommended_action = "Do not rewrite — prose already reads human."
    elif slop_score <= 35:
        verdict = "LIGHT_TELLS"
        recommended_action = "Run polish mode (surgical span fixes + rhythm)."
    else:
        verdict = "HEAVY_SLOP"
        recommended_action = "Run rewrite mode (full structural rebuild)."

    violations.sort(key=lambda v: (v["tier"], -v["weight"], v["line"]))

    return {
        "slop_score": slop_score,
        "verdict": verdict,
        "recommended_action": recommended_action,
        "style": style,
        "tier_1_count": tier_1_count,
        "category_points": category_points,
        "stylometrics": stylo,
        "unicode_junk_removed": unicode_hits,
        "violations": violations,
    }


def render_pretty(result: dict[str, Any], label: str) -> str:
    score = result["slop_score"]
    verdict = result["verdict"]
    color = "\033[92m" if verdict == "CLEAN" else ("\033[93m" if verdict == "LIGHT_TELLS" else "\033[91m")
    reset = "\033[0m"
    bold = "\033[1m"
    dim = "\033[2m"

    filled = round(score / 2.5)
    bar = "█" * filled + "░" * (40 - filled)
    stylo = result["stylometrics"]
    cats = result["category_points"]

    lines = [
        f"\n{bold}humanizer-pro · deterministic slop audit{reset}  {dim}({label} · style={result['style']}){reset}",
        f"{color}{bold}SLOP SCORE: {score:>3} / 100  [{verdict}]{reset}",
        f"{color}[{bar}]{reset}",
        (
            f"  Words: {stylo['word_count']}  |  "
            f"Reading Grade: {stylo['reading_grade']}  |  "
            f"Burstiness SD: {stylo['burstiness_sd']}  |  "
            f"Em-dashes: {stylo['em_dash_count']}"
        ),
        (
            f"  Breakdown -> Structural: {cats['structural']}  "
            f"Lexical: {cats['lexical']}  "
            f"Filler: {cats['filler']}  "
            f"Formatting: {cats['formatting']}  "
            f"Stylometric: {cats['stylometric']}"
        ),
        f"  Action: {result['recommended_action']}",
    ]

    viols = result["violations"]
    if viols:
        lines.append(f"\n{bold}Flagged Spans ({len(viols)}):{reset}")
        for v in viols[:15]:
            t_tag = f"T{v['tier']}"
            lines.append(
                f"  L{v['line']:<3} [{t_tag} · {v['id']}] \"{v['span']}\" — {dim}{v['why']}{reset}"
            )
        if len(viols) > 15:
            lines.append(f"  {dim}... +{len(viols) - 15} more (use --json for full list){reset}")
    else:
        lines.append(f"\n{color}Zero tells detected.{reset}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="humanizer-pro deterministic slop scorer")
    parser.add_argument("file", help="Path to markdown/text file (or '-' for stdin)")
    parser.add_argument(
        "--style",
        default="founder-direct",
        choices=["founder-direct", "social-punchy", "essay", "technical-docs", "my-voice"],
    )
    parser.add_argument("--threshold", type=int, default=None, help="Fail with exit 1 if slop_score > threshold or tier_1_count > 0")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print JSON output")
    parser.add_argument("--pretty", action="store_true", help="Print colored terminal meter")
    parser.add_argument("--sanitize", action="store_true", help="Rewrite file in place removing Unicode lookalike junk")
    args = parser.parse_args()

    if args.file == "-":
        text = sys.stdin.read()
        label = "stdin"
    else:
        p = Path(args.file)
        text = p.read_text(encoding="utf-8")
        label = p.name
        if args.sanitize:
            clean, n = sanitize_text(text)
            if n:
                p.write_text(clean, encoding="utf-8")
            text = clean

    res = score_text(text, style=args.style)
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        print(render_pretty(res, label))

    if args.threshold is not None:
        if res["slop_score"] > args.threshold or res["tier_1_count"] > 0:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
