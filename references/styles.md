# Voice Profiles & 50-Point Editorial Rubric (`humanizer-pro`)

## 1. Five Built-In Style Modes

### `founder-direct` *(Default)*
- **Audience:** Founders, operators, buyers, readers with zero patience for fluff.
- **Mechanics:** Lead with the sharpest fact or claim in line 1. Concrete nouns and active verbs. No throat-clearing, no summary paragraph at the end. Mix short declarative lines (6–10 words) with tighter explanatory sentences (14–22 words). Target reading grade `6–9`.

### `social-punchy`
- **Audience:** X, LinkedIn, Threads, short-form builder notes.
- **Mechanics:** Short skimmable paragraphs (1–3 lines max). Conversational spoken flow — read it out loud; if you'd never say it to a friend over coffee, cut it. Hard ban on `really`, `very`, `just`, `actually`. Strong verbs (*"doubled"*, not *"grew really fast"*). Clean bullet lists whenever enumerating 3+ items. Target reading grade `<= 6.5`.

### `essay`
- **Audience:** Long-form newsletters, Substacks, essays.
- **Mechanics:** Preserves nuance, storytelling rhythm, and natural transitions while eliminating AI structural tells (negation frames, trailing `-ing` tails, fake-profound closers). Permits longer thoughtful sentences balanced by short turns. Never flattens personality or opinion.

### `technical-docs`
- **Audience:** READMEs, RFCs, architecture docs, changelogs.
- **Mechanics:** Precision first. Suppresses false positives on standard engineering vocabulary (`robust`, `ecosystem`, `seamless`, `scalable`, `comprehensive`, `leverage`). Keeps code blocks, CLI flags, file paths, and version numbers untouched. Eliminates marketing puffery and filler transitions.

### `my-voice`
- **Audience:** Any user who wants zero drift from their own writing voice.
- **Mechanics:** Before rewriting, read 3–5 real samples in `voice-samples/` (ignore `README.md`). Extract:
  - Average sentence length & punctuation habits
  - Formality level (contractions, direct "you/I", slang tolerance)
  - Paragraph density and opening/closing style
  Then edit the draft strictly to remove AI tells while matching those samples — **minimum effective edit** so strong human sentences stay untouched.

---

## 2. Stop-Slop 50-Point Editorial Rubric

Score every rewrite internally before running `scripts/score.py` and `scripts/fact_guard.py`.
**Minimum bar: `>= 40 / 50` (and no single dimension `< 7`).**

| Dimension | 1–4 (Slop) | 5–7 (Passable) | 8–10 (Human Craft) |
|---|---|---|---|
| **1. Directness** | Throat-clearing opener, buried point, recap closer | Clear point by paragraph 2 | First sentence lands the real claim or fact immediately |
| **2. Rhythm & Burstiness** | Uniform sentence lengths, stacked triplets, em-dash chains | Some variation | Natural spoken flow; crisp short turns mixed with clean explanations |
| **3. Trust & Grounding** | Vague authority (*"experts say"*), padded adjectives | Facts intact, minor fluff | Every claim anchored in concrete specifics from the input; passes Portability Test |
| **4. Authenticity** | Sounds like a polite corporate chatbot | Neutral, clean | Distinct human conviction; zero AI cliché templates |
| **5. Density** | Wordy, repetitive, filler adverbs | Reasonably tight | Zero wasted words; strong verbs carry the weight |
