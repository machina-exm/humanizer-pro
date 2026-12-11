#!/usr/bin/env node
/**
 * humanizer-pro PostToolUse Guard Hook (zero dependencies).
 *
 * Wire into Claude Code / Antigravity / Codex PostToolUse on Write/Edit tool calls.
 * Whenever an agent writes a prose file (.md, .mdx, .txt), runs `scripts/score.py`
 * locally (zero LLM cost, zero network) and prints a concise nudge if slop_score > threshold.
 *
 * Env config:
 *   HUMANIZER_THRESHOLD (default: 20)
 *   HUMANIZER_STYLE     (default: founder-direct)
 */
const { execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const PROSE_EXTS = new Set([".md", ".mdx", ".txt"]);
const SKIP_FILES = new Set(["SKILL.md", "CHANGELOG.md", "LICENSE", "LICENSE.md"]);
const THRESHOLD = Number(process.env.HUMANIZER_THRESHOLD || 20);
const STYLE = process.env.HUMANIZER_STYLE || "founder-direct";
const SCORE_SCRIPT = path.resolve(__dirname, "..", "scripts", "score.py");

function readStdin() {
  try {
    return fs.readFileSync(0, "utf8");
  } catch {
    return "";
  }
}

function main() {
  const raw = readStdin().trim();
  if (!raw) process.exit(0);

  let payload;
  try {
    payload = JSON.parse(raw);
  } catch {
    process.exit(0);
  }

  const filePath =
    payload?.tool_input?.file_path ||
    payload?.tool_input?.path ||
    payload?.tool_input?.Path ||
    "";

  if (!filePath || !fs.existsSync(filePath)) process.exit(0);
  const base = path.basename(filePath);
  const ext = path.extname(filePath).toLowerCase();
  if (!PROSE_EXTS.has(ext) || SKIP_FILES.has(base)) process.exit(0);

  // Skip tiny files (< 40 words)
  const content = fs.readFileSync(filePath, "utf8");
  if (content.split(/\s+/).filter(Boolean).length < 40) process.exit(0);

  try {
    const out = execFileSync("python3", [SCORE_SCRIPT, filePath, "--style", STYLE, "--json"], {
      encoding: "utf8",
      timeout: 5000,
    });
    const res = JSON.parse(out);
    if (res.slop_score > THRESHOLD || res.tier_1_count > 0) {
      const top = (res.violations || [])
        .slice(0, 4)
        .map((v) => `L${v.line} [${v.id}] "${v.span}"`)
        .join("; ");
      const msg =
        `[humanizer-pro guard] ${base} scored ${res.slop_score}/100 (${res.verdict}, ` +
        `threshold ${THRESHOLD}). Top tells: ${top}. ` +
        `Run humanizer-pro (polish or rewrite) and re-verify with scripts/score.py + scripts/fact_guard.py.`;
      process.stderr.write(msg + "\n");
      process.exit(2);
    }
  } catch {
    // Fail open on hook runtime errors so normal editing is never blocked
    process.exit(0);
  }
}

main();
