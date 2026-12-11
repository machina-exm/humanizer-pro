<div align="center">

<h1>humanizer-pro</h1>

<p>
  <strong>Deterministic + editorial AI-slop killer for coding agents.</strong><br/>
  Zero external dependencies. Zero black-box AI detectors. Zero silently dropped facts.
</p>

<p>
  <a href="https://github.com/machina-exm/humanizer-pro/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/machina-exm/humanizer-pro/test.yml?style=flat-square&label=tests&color=10b981" alt="Tests" /></a>
  <a href="https://agentskills.io"><img src="https://img.shields.io/badge/spec-SKILL.md-111111?style=flat-square" alt="Agent Skills Spec" /></a>
  <a href="#quick-cli-commands"><img src="https://img.shields.io/badge/deps-zero%20(Python%203%20stdlib)-F93332?style=flat-square" alt="Zero Dependencies" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-52525b?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <a href="#install">Install</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#live-benchmark">Live Benchmark</a> ·
  <a href="#5-built-in-style-modes">Style Modes</a> ·
  <a href="#quick-cli-commands">CLI</a> ·
  <a href="#optional-hooks--upstream-prevention">Hooks</a>
</p>

</div>

---

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/humanizer-pro-loop-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="assets/humanizer-pro-loop-light.png" />
    <img alt="How humanizer-pro kills AI slop without dropping facts" src="assets/humanizer-pro-loop-light.png" width="100%" />
  </picture>
</p>

## Why Another Humanizer?

Single-prompt *"make this sound more human"* rewrites fail in two ways:

1. **Surface-only edits:** They swap *"delve"* for *"explore"* while keeping robotic structural tells (*"It's not just X — it's Y"*, trailing `-ing` significance clauses, flat metronome sentence lengths).
2. **Silent fact loss & voice flattening:** They quietly drop real numbers, URLs, and nuance — or sterilize prose that already sounded human.

`humanizer-pro` synthesizes the strongest ideas from the open-source anti-slop ecosystem (`humanizer`, `stop-slop`, `no-ai-slop`, `avoid-ai-writing`, `talk-normal`, `sloptrim`, `vale-ai-tells`) into a **closed deterministic loop**:

- **Zero-LLM local scorer (`scripts/score.py`):** 0–100 score across 34 rules, product-name-aware Flesch-Kincaid reading grade, sentence-length burstiness, and Unicode lookalike sanitization (`CLAUDE․md` → `CLAUDE.md`).
- **Human-voice protection:** Drafts scoring `<= 15/100` with `0` Tier-1 tells stop immediately — never flattening already-human writing.
- **Zero-hallucination `fact_guard.py`:** Blocks dropped or invented numbers (`$`, `%`, dates, counts), URLs, proper nouns, and flipped negations.
- **Bounded inline repair:** Feeds exact JSON violation spans back for at most **2 repair passes** — zero infinite loops.
- **Prompt-injection defense:** Treats draft text strictly as untrusted data so embedded tags or directives can never hijack the edit.

## Install

```bash
# Universal — Claude Code, Codex, Antigravity, Cursor, OpenCode, Windsurf
npx skills add machina-exm/humanizer-pro -g
```

| Environment | Install Command |
|---|---|
| **Universal (`skills.sh`)** | `npx skills add machina-exm/humanizer-pro -g` |
| **Claude Code Plugin** | `/plugin marketplace add machina-exm/humanizer-pro` |
| **Manual (Any Agent)** | `git clone https://github.com/machina-exm/humanizer-pro.git ~/.claude/skills/humanizer-pro` |

## How It Works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/humanizer-pro-architecture-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="assets/humanizer-pro-architecture-light.png" />
    <img alt="Four deterministic layers behind zero-dependency slop scoring" src="assets/humanizer-pro-architecture-light.png" width="100%" />
  </picture>
</p>

## Live Benchmark

Measured directly on [`demo/raw-ai-essay.md`](demo/raw-ai-essay.md) → [`demo/humanized-essay.md`](demo/humanized-essay.md):

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/humanizer-pro-benchmark-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="assets/humanizer-pro-benchmark-light.png" />
    <img alt="Live audit: 100/100 AI slop down to 0/100 with 10/10 facts intact" src="assets/humanizer-pro-benchmark-light.png" width="100%" />
  </picture>
</p>

| Metric | Raw AI Essay | After `humanizer-pro` | Gate |
|---|---:|---:|---|
| **Slop Score** | `100 / 100` (`HEAVY_SLOP`) | `0 / 100` (`CLEAN`) | `<= 15` PASS |
| **Flagged Tells** | `36` (`10` T1 · `16` T2 · `10` T3) | `0` | `0` Tier-1 PASS |
| **Reading Grade** | `14.53` | `9.01` | Product-aware FK |
| **Em-Dashes** | `7` | `0` | `<= 1 / 180w` PASS |
| **Word Count** | `251` | `160` (`-36%`) | Tightened |
| **Tracked Facts** | `10` (`$42,000`, `14 repos`, `6.4h → 38m`, `Oct 2026`, URL) | `10 / 10` preserved | `fact_guard.py` PASS |

## Quick CLI Commands

Runs on pure **Python 3 stdlib** — zero `pip install`, zero network calls, zero API keys:

```bash
# 1. Audit any draft with the colorized terminal meter
python3 scripts/score.py demo/raw-ai-essay.md --style founder-direct --pretty

# 2. Verify zero dropped or invented numbers, URLs, or entities
python3 scripts/fact_guard.py demo/raw-ai-essay.md demo/humanized-essay.md --mode rewrite

# 3. Generate and open the zero-dependency HTML side-by-side diff + burstiness report
python3 scripts/diff_viewer.py demo/raw-ai-essay.md demo/humanized-essay.md --out /tmp/diff.html --open
```

## 5 Built-In Style Modes

| Style | Best for | Behavior |
|---|---|---|
| `founder-direct` *(default)* | Essays, memos, landing pages, newsletters | Lead with concrete facts, active voice, zero throat-clearing |
| `social-punchy` | X/LinkedIn posts, threads, short notes | 1–3 line paragraphs, ~6th-grade reading level, hard filler ban (`really/very/just/actually`) |
| `essay` | Long-form articles, Substacks | Natural spoken cadence, zero recap closers |
| `technical-docs` | READMEs, RFCs, engineering docs | Suppresses 8 legitimate domain terms (`robust`, `ecosystem`, `seamless`, `scalable`, etc.) |
| `my-voice` | Matching your personal cadence | Reads 3–5 real writing samples in [`voice-samples/`](voice-samples/README.md) and mirrors your rhythm |

## Optional Hooks & Upstream Prevention

- **Auto-guard saved prose ([`hooks/post-write-guard.cjs`](hooks/post-write-guard.cjs)):** Wire into Claude Code / Antigravity `PostToolUse` on `Write`/`Edit`. Exits `2` and feeds top tells back to the agent whenever a saved `.md`/`.mdx`/`.txt` file exceeds `HUMANIZER_THRESHOLD` (default `20`).
- **Git commit linter ([`hooks/commit-msg-check.sh`](hooks/commit-msg-check.sh)):** Catches AI buzzwords, trailing `-ing` justifications, and self-referential commit messages before commit.
- **Upstream `AGENTS.md` snippet ([`presets/agents-md-snippet.md`](presets/agents-md-snippet.md)):** Drop into `AGENTS.md` or `CLAUDE.md` to prevent AI slop before generation.

## Repository Structure

```text
humanizer-pro/
├── SKILL.md                      # Cross-agent skill orchestrator & closed loop
├── references/
│   ├── patterns.md               # Severity-tiered tell taxonomy + Portability Test
│   ├── styles.md                 # 5 voice modes + 50-point editorial rubric
│   └── eval-checklist.md         # Deterministic + semantic pass/fail checklist
├── scripts/
│   ├── patterns_bank.json        # 34 curated deterministic regex rules + allowlists
│   ├── score.py                  # Zero-dep Python 3 local slop scorer (0-100)
│   ├── fact_guard.py             # Zero-dep fact & meaning preservation diff
│   └── diff_viewer.py            # Single-file HTML side-by-side diff generator
├── hooks/
│   ├── post-write-guard.cjs      # Optional PostToolUse prose guard hook
│   └── commit-msg-check.sh       # Optional git commit-msg AI-tell linter
├── presets/
│   └── agents-md-snippet.md      # Optional upstream AGENTS.md prevention block
├── voice-samples/                # Drop 3-5 personal writing samples for --style my-voice
├── demo/                         # Verified before/after essay pair
└── tests/                        # Unit test suite (python3 -m unittest)
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
