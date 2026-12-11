#!/usr/bin/env python3
"""humanizer-pro zero-dependency single-file HTML Side-by-Side Diff Viewer.

Generates a sleek dark-mode HTML comparison report showing:
  - Slop Score drop (before -> after) with animated progress bars
  - Reading Grade, Word Count delta, and Fact Guard preservation badge
  - Sentence-length burstiness SVG sparklines (flat AI metronome vs human cadence)
  - Side-by-side prose panes with highlighted AI tells and rule-ID hover tooltips

Usage:
  python3 scripts/diff_viewer.py <before-file> <after-file> [--style founder-direct]
                                        [--mode rewrite] [--out /tmp/humanizer-diff.html] [--open]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from fact_guard import check_fact_guard  # noqa: E402
from score import DEFAULT_BANK_PATH, score_text  # noqa: E402


def _sparkline_svg(lengths: list[int], color: str) -> str:
    if not lengths:
        return '<svg viewBox="0 0 220 44" width="220" height="44"></svg>'
    w, h = 220, 44
    pad = 4
    max_v = max(max(lengths), 24)
    n = len(lengths)
    bar_w = max(4.0, (w - pad * 2) / max(n, 1) - 3.0)
    step = (w - pad * 2) / max(n, 1)
    bars: list[str] = []
    for i, val in enumerate(lengths):
        bh = max(3.0, (val / max_v) * (h - pad * 2))
        x = pad + i * step
        y = h - pad - bh
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
            f'rx="2" fill="{color}" opacity="0.88"><title>Sentence {i+1}: {val} words</title></rect>'
        )
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg">{"".join(bars)}</svg>'


def _highlight_violations(text: str, violations: list[dict[str, Any]], bank_path: Path = DEFAULT_BANK_PATH) -> str:
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    active_ids = {v["id"] for v in violations}
    rules = [r for r in bank.get("rules", []) if r["id"] in active_ids]

    spans: list[tuple[int, int, str, str, int]] = []
    for r in rules:
        for m in re.finditer(r["pattern"], text, re.I | re.M):
            spans.append((m.start(), m.end(), r["id"], r["why"], int(r["tier"])))

    # Sort longest/earliest first and drop overlaps
    spans.sort(key=lambda s: (s[0], -(s[1] - s[0])))
    clean: list[tuple[int, int, str, str, int]] = []
    last_end = 0
    for s in spans:
        if s[0] >= last_end:
            clean.append(s)
            last_end = s[1]

    parts: list[str] = []
    cursor = 0
    for start, end, rid, why, tier in clean:
        if start > cursor:
            parts.append(html.escape(text[cursor:start]))
        cls = "mark-t1" if tier == 1 else ("mark-t2" if tier == 2 else "mark-t3")
        tip = html.escape(f"[{rid}] {why}")
        chunk = html.escape(text[start:end])
        parts.append(f'<mark class="{cls}" title="{tip}">{chunk}<span class="tag">{html.escape(rid)}</span></mark>')
        cursor = end
    if cursor < len(text):
        parts.append(html.escape(text[cursor:]))

    joined = "".join(parts)
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", joined) if p.strip()]
    return "\n".join(f"<p>{p.replace(chr(10), '<br/>')}</p>" for p in paragraphs)


def build_html(
    before_text: str,
    after_text: str,
    style: str = "founder-direct",
    mode: str = "rewrite",
    before_name: str = "raw-ai.md",
    after_name: str = "humanized.md",
) -> str:
    b_res = score_text(before_text, style=style)
    a_res = score_text(after_text, style=style)
    fg = check_fact_guard(before_text, after_text, mode=mode)

    b_score = b_res["slop_score"]
    a_score = a_res["slop_score"]
    b_stylo = b_res["stylometrics"]
    a_stylo = a_res["stylometrics"]

    wc_delta = round(((a_stylo["word_count"] - b_stylo["word_count"]) / max(1, b_stylo["word_count"])) * 100)
    wc_sign = "+" if wc_delta > 0 else ""

    before_html = _highlight_violations(before_text, b_res["violations"])
    after_html = _highlight_violations(after_text, a_res["violations"])

    b_spark = _sparkline_svg(b_stylo["sentence_lengths"], "#F43F5E")
    a_spark = _sparkline_svg(a_stylo["sentence_lengths"], "#10B981")

    fg_badge = (
        f'<span class="pill pill-green">PASS · {fg["facts_preserved"]}/{fg["facts_tracked"]} Facts Preserved</span>'
        if fg["passed"]
        else f'<span class="pill pill-red">FAIL · {len(fg["violations"])} Issue(s)</span>'
    )

    cats = ["structural", "lexical", "filler", "formatting", "stylometric"]
    cat_rows = []
    for c in cats:
        bv = b_res["category_points"][c]
        av = a_res["category_points"][c]
        cat_rows.append(
            f'<div class="cat-row"><span class="cat-name">{c.title()}</span>'
            f'<span class="mono red">{bv}</span><span class="arrow">→</span>'
            f'<span class="mono green">{av}</span></div>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>humanizer-pro · {html.escape(before_name)} → {html.escape(after_name)}</title>
<style>
  :root {{
    --bg: #0A0C10; --panel: #11141B; --card: #161B24; --border: rgba(255,255,255,0.08);
    --text: #ECEFF4; --muted: #8B95A7; --red: #F43F5E; --amber: #F59E0B; --green: #10B981; --indigo: #818CF8;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif;
    line-height: 1.6; padding: 28px 32px 48px;
  }}
  .mono {{ font-family: ui-monospace, "SF Mono", Menlo, monospace; font-variant-numeric: tabular-nums; }}
  .wrap {{ max-width: 1360px; margin: 0 auto; }}
  .header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; gap: 16px; flex-wrap: wrap; }}
  .brand {{ font-size: 13px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }}
  .brand strong {{ color: var(--text); }}
  .pill {{ display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
  .pill-green {{ background: rgba(16,185,129,0.14); color: #34D399; border: 1px solid rgba(16,185,129,0.35); }}
  .pill-red {{ background: rgba(244,63,94,0.14); color: #FB7185; border: 1px solid rgba(244,63,94,0.35); }}
  .pill-neutral {{ background: rgba(255,255,255,0.06); color: var(--muted); border: 1px solid var(--border); }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .kpi {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }}
  .kpi-label {{ font-size: 12px; color: var(--muted); margin-bottom: 6px; }}
  .kpi-val {{ font-size: 28px; font-weight: 700; display: flex; align-items: baseline; gap: 10px; }}
  .kpi-sub {{ font-size: 12px; color: var(--muted); margin-top: 6px; }}
  .red {{ color: var(--red); }} .green {{ color: var(--green); }} .amber {{ color: var(--amber); }}
  .arrow {{ color: var(--muted); font-size: 18px; }}
  .meter {{ height: 7px; border-radius: 99px; background: rgba(255,255,255,0.07); overflow: hidden; margin-top: 10px; }}
  .meter-fill {{ height: 100%; border-radius: 99px; }}
  .strip {{ display: grid; grid-template-columns: 1.3fr 1fr 1fr; gap: 14px; margin-bottom: 20px; }}
  .box {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px 18px; }}
  .box-title {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 10px; }}
  .cats {{ display: flex; gap: 14px; flex-wrap: wrap; }}
  .cat-row {{ display: flex; align-items: center; gap: 6px; font-size: 13px; background: var(--card); padding: 6px 10px; border-radius: 8px; border: 1px solid var(--border); }}
  .cat-name {{ color: var(--muted); }}
  .diff-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .pane {{ background: var(--panel); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; display: flex; flex-direction: column; }}
  .pane-head {{ padding: 13px 18px; background: var(--card); border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; }}
  .pane-title {{ font-size: 13px; font-weight: 600; }}
  .pane-body {{ padding: 20px 22px; font-size: 15px; line-height: 1.72; color: #DCE2EC; }}
  .pane-body p {{ margin: 0 0 14px; }} .pane-body p:last-child {{ margin-bottom: 0; }}
  mark {{ background: transparent; color: inherit; border-radius: 5px; padding: 1px 4px; position: relative; }}
  .mark-t1 {{ background: rgba(244,63,94,0.22); border-bottom: 2px solid var(--red); }}
  .mark-t2 {{ background: rgba(245,158,11,0.18); border-bottom: 2px solid var(--amber); }}
  .mark-t3 {{ background: rgba(129,140,248,0.18); border-bottom: 1px dashed var(--indigo); }}
  .tag {{ font-family: ui-monospace, Menlo, monospace; font-size: 10px; margin-left: 5px; padding: 1px 5px; border-radius: 4px; background: rgba(0,0,0,0.45); color: #FDA4AF; vertical-align: middle; }}
  .mark-t2 .tag {{ color: #FCD34D; }} .mark-t3 .tag {{ color: #C7D2FE; }}
  @media (max-width: 960px) {{ .kpi-grid, .strip, .diff-grid {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <div>
      <div class="brand"><strong>humanizer-pro</strong> · deterministic slop audit &amp; diff</div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
      <span class="pill pill-neutral">Style: {html.escape(style)}</span>
      <span class="pill pill-neutral">Mode: {html.escape(mode)}</span>
      {fg_badge}
    </div>
  </div>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">Slop Score (0 = Clean)</div>
      <div class="kpi-val mono"><span class="red">{b_score}</span><span class="arrow">→</span><span class="green">{a_score}</span></div>
      <div class="meter"><div class="meter-fill" style="width:{max(3, a_score)}%;background:var(--green);"></div></div>
      <div class="kpi-sub">{b_res["verdict"]} → {a_res["verdict"]} ({len(b_res["violations"])} → {len(a_res["violations"])} tells)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Reading Grade (Flesch-Kincaid)</div>
      <div class="kpi-val mono"><span class="amber">{b_stylo["reading_grade"]}</span><span class="arrow">→</span><span class="green">{a_stylo["reading_grade"]}</span></div>
      <div class="kpi-sub">Product &amp; brand names excluded from complexity penalty</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Sentence Burstiness (SD)</div>
      <div class="kpi-val mono"><span>{b_stylo["burstiness_sd"]}</span><span class="arrow">→</span><span class="green">{a_stylo["burstiness_sd"]}</span></div>
      <div class="kpi-sub">Higher variance = natural human cadence (vs AI metronome)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Word Count &amp; Tightness</div>
      <div class="kpi-val mono"><span>{b_stylo["word_count"]}</span><span class="arrow">→</span><span>{a_stylo["word_count"]}</span></div>
      <div class="kpi-sub mono">{wc_sign}{wc_delta}% length · Em-dashes: {b_stylo["em_dash_count"]} → {a_stylo["em_dash_count"]}</div>
    </div>
  </div>

  <div class="strip">
    <div class="box">
      <div class="box-title">Category Breakdown (Before → After)</div>
      <div class="cats">{"".join(cat_rows)}</div>
    </div>
    <div class="box">
      <div class="box-title">Before · Sentence Length Cadence</div>
      {b_spark}
    </div>
    <div class="box">
      <div class="box-title">After · Sentence Length Cadence</div>
      {a_spark}
    </div>
  </div>

  <div class="diff-grid">
    <div class="pane">
      <div class="pane-head">
        <span class="pane-title">BEFORE · {html.escape(before_name)}</span>
        <span class="pill pill-red mono">{b_score}/100 · {len(b_res["violations"])} flags</span>
      </div>
      <div class="pane-body">{before_html}</div>
    </div>
    <div class="pane">
      <div class="pane-head">
        <span class="pane-title">AFTER · {html.escape(after_name)}</span>
        <span class="pill pill-green mono">{a_score}/100 · {len(a_res["violations"])} flags</span>
      </div>
      <div class="pane-body">{after_html}</div>
    </div>
  </div>
</div>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="humanizer-pro HTML side-by-side diff viewer")
    parser.add_argument("before", help="Original draft file")
    parser.add_argument("after", help="Humanized draft file")
    parser.add_argument("--style", default="founder-direct")
    parser.add_argument("--mode", default="rewrite", choices=["polish", "rewrite"])
    parser.add_argument("--out", default="/tmp/humanizer-diff.html")
    parser.add_argument("--open", action="store_true", dest="open_browser")
    args = parser.parse_args()

    bp, ap = Path(args.before), Path(args.after)
    doc = build_html(
        bp.read_text(encoding="utf-8"),
        ap.read_text(encoding="utf-8"),
        style=args.style,
        mode=args.mode,
        before_name=bp.name,
        after_name=ap.name,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    print(f"Wrote diff viewer to {out_path}")
    if args.open_browser:
        opener = "open" if sys.platform == "darwin" else "xdg-open"
        subprocess.run([opener, str(out_path)], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
