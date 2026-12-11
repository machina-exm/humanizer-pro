# Anti-Slop Pattern Catalog (`humanizer-pro`)

Severity-ordered taxonomy synthesizing Wikipedia's *Signs of AI writing*, production linting rules, and empirical LLM stylometrics.

---

## Tier 1 — Structural Kills (One Sighting Justifies an Edit)

### 1. Throat-Clearing & Hype Openers
Cut any opening that announces importance instead of delivering a fact:
- *"In today's rapidly evolving landscape..."* / *"In an era where..."*
- *"This changes everything."* / *"Most people don't realize..."*
- *"Here's the thing:"* / *"Here's the kicker:"* / *"Let's dive in."*
- *"Hot take:"* / *"Unpopular opinion:"* / *"What nobody tells you..."*

### 2. Negation / Antithesis Frames (Top Structural AI Tell)
LLMs default to binary contrast templates everywhere:
- *"It's not just X — it's Y."* / *"This isn't about X; it's about Y."*
- *"Not only does it X, it also Y."*
- *"X, rather than Y."* (when used rhetorically rather than to clarify a real technical distinction)
- *"More than just a tool, it's a paradigm shift."*
**Fix:** State Y directly. If the contrast actually matters, anchor both sides in concrete mechanism.

### 3. Trailing `-ing` Significance Participles
The single most reliable academic/corporate AI sentence ending:
- *"...underscoring the vital role of..."*
- *"...highlighting the broader implications for..."*
- *"...reflecting a fundamental shift in..."*
- *"...paving the way for future innovation."*
**Fix:** Delete the entire participial tail. If it held a real consequence, make it its own plain sentence.

### 4. Generic Recap Closers & Fake-Profound Kickers
- *"In conclusion..."* / *"Ultimately, the future belongs to..."*
- *"At the end of the day..."* / *"Only time will tell."*
- Dramatic 3-word fragments tacked onto the end (*"Speed wins. Simple."* / *"Quiet. Lethal. Inevitable."*).
**Fix:** End on the last concrete fact, action, or observation.

### 5. Narrator-from-a-Distance & Vague Authority
- *"Experts say..."* / *"Industry leaders increasingly recognize..."* / *"Observers note..."*
- **Fix:** Name the actual source from the input, or cut the attribution.

---

## Tier 2 — Lexical & Cliché Tells (Wikipedia + Production Kill List)

High-precision AI vocabulary tells (flagged automatically in `scripts/patterns_bank.json`):
- **Verbs:** `delve`, `embark`, `foster`, `garner`, `harness`, `illuminate`, `leverage` *(prose)*, `navigate` *(metaphorical)*, `spearhead`, `transcend`, `underscore`, `unleash`, `unlock` *(abstract)*
- **Adjectives:** `beacon`, `bustling`, `captivating`, `comprehensive`, `crucial`, `cutting-edge`, `elevated`, `ever-evolving`, `game-changing`, `groundbreaking`, `holistic`, `intricate`, `meticulous`, `multifaceted`, `nuanced`, `paramount`, `pivotal`, `realm`, `revolutionary`, `seamless`, `symphony`, `tapestry`, `testament`, `transformative`, `unprecedented`, `vibrant`
- **Hard Fillers (cut in all styles unless quoted):** `really`, `very`, `just`, `actually`

### Context-Aware Allowlist (`--style technical-docs`)
In real engineering documentation, these terms have literal technical meanings and are **suppressed** from false-positive penalties:
- `robust`, `ecosystem`, `seamless`, `scalable`, `leverage`, `pipeline`, `architecture`, `orchestrate`, `comprehensive`

---

## Tier 3 — Formatting, Leftovers & Stylometrics

1. **Em-Dash Overuse:** More than 1 em-dash (`—`) per 150 words signals AI cadence. Replace with periods, commas, or parentheses.
2. **Unicode Lookalikes & Invisible Junk:** Auto-scrub zero-width spaces (`\u200b`), non-breaking spaces (`\u00a0`), and lookalike dots (`CLAUDE․md` -> `CLAUDE.md`).
3. **Chatbot Residue:** *"Certainly!"*, *"Great question!"*, *"I hope this helps!"*, *"Feel free to reach out"*, `?utm_source=chatgpt.com`.
4. **Bold-Label Bullet Lists:** Lists where every bullet follows `- **Bold Phrase:** Explanation...` (classic LLM listicle formatting). Vary structure or write tight prose.
5. **Metronome Rhythm (Low Burstiness):** If sentence-length standard deviation drops below `4.0` words across 5+ sentences, sentences feel machine-stamped. Break long clauses; mix 5-word sentences with 18-word ones.
6. **Tricolon Fatigue:** Repeated *"A, B, and C"* triplets in back-to-back sentences.

---

## The Portability Test (Semantic Rule)

Read every paragraph and ask:
> *"Could I paste this sentence onto a competitor's site or another topic without changing a word?"*

If **yes**, it is filler. Delete it or replace it with a specific fact, number, mechanism, or consequence already present in the source draft.
