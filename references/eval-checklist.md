# Verification Checklist & Bounded Repair Protocol (`humanizer-pro`)

Run this checklist after every rewrite pass — deterministic code first, semantic review second.

## Deterministic Pass/Fail Gate (Automated)
1. `python3 scripts/score.py <output> --style <style> --threshold 15 --json` -> **MUST EXIT 0**
   - `slop_score <= 15`
   - `0` Tier-1 structural violations (banned openers, negation frames, trailing `-ing` significance tails, chatbot residue)
   - `0` Unicode lookalikes or invisible zero-width characters
2. `python3 scripts/fact_guard.py <input> <output> --mode <polish|rewrite> --json` -> **MUST EXIT 0**
   - **Zero dropped numbers** (counts, `$` figures, `%`, years, multipliers)
   - **Zero dropped URLs** or code identifiers
   - **Zero invented numbers or URLs** not present in `<input>`
   - **Zero polarity flips** (negation dropped or inverted next to key claims)
   - **No runaway bloat** (rewrite word count `<= 1.20x` original unless original was ultra-short `< 40` words)
   - In `polish` mode: structure overlap remains balanced (does not silently wipe and fabricate an unrelated essay)

## Semantic Self-Check (5 Yes/No Questions)
1. Does the first sentence deliver a concrete fact, tension, or point (zero throat-clearing)?
2. Does every paragraph pass the **Portability Test** (could not be pasted unchanged onto a random competitor's blog)?
3. Did you delete **every** rhetorical *"not just X, it's Y"* / *"isn't about X — it's about Y"* frame?
4. Read aloud: does any sentence trip over stacked adverbs, corporate buzzwords, or fake profundity?
5. Does the final sentence end on substance instead of a generic summary or *"In conclusion..."*?

## Bounded Repair Loop
- **Pass 1 Fail:** Read exact `violations[]` from `score.py` and `fact_guard.py`. Fix ONLY the flagged lines/missing facts. Re-run both scripts.
- **Pass 2 Fail:** Apply one final targeted surgical fix. Re-run both scripts.
- **After Pass 2:** Stop. Never loop infinitely. Report any residual edge case (e.g., an intentional direct quote containing a flagged word) clearly to the user.
