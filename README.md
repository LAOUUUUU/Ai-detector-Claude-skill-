# AI Detector v6

![Version](https://img.shields.io/badge/version-6.0-blue?style=flat-square)
![Claude](https://img.shields.io/badge/Claude-Opus_5.5+-blueviolet?style=flat-square&logo=anthropic)
![Skill](https://img.shields.io/badge/type-Claude_Skill-orange?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Layers](https://img.shields.io/badge/analysis_layers-7-red?style=flat-square)
![AI Patterns](https://img.shields.io/badge/patterns_tracked-150+-yellow?style=flat-square)
![Language](https://img.shields.io/badge/language-English-lightgrey?style=flat-square)
![GitHub stars](https://img.shields.io/github/stars/LAOUUUUU/Ai-detector-Claude-skill-?style=flat-square)
![GitHub forks](https://img.shields.io/github/forks/LAOUUUUU/Ai-detector-Claude-skill-?style=flat-square)
![Visitors](https://api.visitorbadge.io/api/visitors?path=https%3A%2F%2Fgithub.com%2FLAOUUUUU%2FAi-detector-Claude-skill-&countColor=%23263759&style=flat-square)
![Tests](https://img.shields.io/badge/tests-pytest-brightgreen?style=flat-square)

A Claude skill that scores text for signs of AI writing, guesses which lab's model it most resembles, and checks for hidden characters and watermark traces. It reports a calibrated probability with a confidence band. **Detection only:** it never rewrites text or explains how to beat a detector.

## What's New in v6 (December 2026)

- **Watermark & Provenance Check.** A bundled script, [`ai-detector/scripts/scan_text.py`](ai-detector/scripts/scan_text.py), finds zero-width characters, narrow no-break spaces, Unicode tag characters and variation-selector payloads (and decodes any hidden message), homoglyph letters, AI `utm_source` tags, raw ChatGPT citation tokens (`oaicite`, `turn0search`) and assistant boilerplate.
- **Honest about provider watermarks.** Google (SynthID Text), Anthropic (Claude watermark, Aug 2026) and OpenAI (textGrain, EU from Oct 2026) hide keyed watermarks in word choice. Only the provider can check those, so the skill says "not checkable" instead of guessing. See [`docs/decisions/0001-watermark-scope.md`](docs/decisions/0001-watermark-scope.md).
- **Per-lab fingerprints for current models.** OpenAI (GPT-5.x/6), Anthropic (Opus 5/5.5, Fable), Google (Gemini 3/4, Gemma), Meta (Llama, Muse), DeepSeek, Claude-distilled open models (Kimi, GLM, MiniMax), plus an honest "no reliable tells yet" for Qwen, Mistral and Grok. Each signal is dated and sourced. Attribution is to a lab, not an exact model.
- **Em-dash demoted.** GPT-6 Astra and Claude Opus 5.5 nearly stopped using them in 2026, so an em-dash count now barely moves the score and zero em-dashes proves nothing.
- **New 2026 tells.** "This matters" / "why X matters" framing, stated morals, fewer commas, semicolons and parentheses than humans, long "and"-chained sentences, no quoted experts, unverifiable named sources.
- **Fiction tells** from StoryScope: stated theme, tidy linear plot, emotion through bodily sensation.
- **Restored v4 features** that v5 had dropped: Humanized-AI Residue, trailing thoughts as a human signal, the student perfection penalty, the student-weighted persona panel and the translated-text guard.
- **Tests and docs.** `pytest` suite for the scanner and the skill file; research notes in [`docs/research-2026-12.md`](docs/research-2026-12.md).

Full history in [`CHANGELOG.md`](CHANGELOG.md).

## How It Works

1. **Pre-scan** (`scan_text.py`): exact counts for hidden characters, provenance residue, sentence-length spread, opening diversity, function-word ratio, punctuation rates and per-lab phrase hits.
2. **Watermark & Provenance Check:** reports what the pre-scan found and what can't be checked.
3. **Seven weighted layers:**

| Layer | Weight | What it looks at |
|---|---|---|
| Discourse Uniformity | 20% | Paragraph-shape sameness, topic-sentence regularity, restated points, signposting, stated significance, "look ahead" endings |
| Sliding Window + Change-Point | 18% | Per-paragraph predictability; jumps that mark human/AI boundaries |
| Stylometric Predictability | 20% | Burstiness, opening diversity, function words, punctuation profile, default phrasing |
| Voice Consistency | 10% | Formality, contractions, vocabulary tier, pronoun shifts |
| Pattern Detection | 8% | Vocabulary tiers, structural flags, formatting fingerprints, humanized-AI residue, fiction tells, citations, lab fingerprints |
| Persona Panel | 15% | Professor, English teacher (40% for student work), hiring manager, journalist |
| Holistic | 9% | Angle, specifics, surprise, information density |

4. **Tampering modifier** (up to +15%) for hidden payloads, zero-width characters and homoglyphs.
5. **Content-type routing and a confidence band**, with an abstain rule when the band crosses 50%.

| Range | Label |
|---|---|
| 0-15% | Likely human-written |
| 16-30% | Mostly human, minor flags |
| 31-50% | Uncertain, mixed signals |
| 51-70% | Likely AI-assisted |
| 71-85% | Strong AI indicators |
| 86-100% | Almost certainly AI-generated |

## Running the scanner yourself

```bash
python3 ai-detector/scripts/scan_text.py essay.txt          # readable report
python3 ai-detector/scripts/scan_text.py essay.txt --json   # JSON
```

Standard library only. Details in [`docs/modules/scan_text.md`](docs/modules/scan_text.md).

## False Positive Handling

Built-in adjustments for ESL writers, translated text, neurodivergent writers, naturally formal writers, technical writing, assignment constraints and typography (French spacing, editor curly quotes). Every adjustment is stated in the verdict.

## What It Can't Do

- **Provider watermarks:** can't confirm or rule out SynthID, Claude or textGrain watermarks without the provider's key.
- **True perplexity:** no token log-probabilities.
- **Brand-new models:** fingerprints were last updated December 2026, and new model generations break detectors.
- **Exact model names:** lab-level only, and weak outside OpenAI, Anthropic and Google.
- **Short text, code, heavily humanized or summarized text:** low confidence.
- **Proof of authorship:** it reports pattern matches, not proof.

## Installation

Download [`ai-detector.skill`](ai-detector.skill) and install it in Claude, or copy the [`ai-detector/`](ai-detector) folder (with `scripts/`) into your skills folder. The skill triggers when you ask whether text is AI-written, which model wrote it, or whether it has a watermark or hidden characters.

## Usage

- "Is this AI?"
- "Which AI wrote this?"
- "Check this for watermarks or hidden characters"
- "Was this run through a humanizer?"
- "Quick check: is this AI?"

## Development

```bash
python3 -m pytest -q
ruff check ai-detector tests
```

`SKILL.md` at the repo root is a copy of `ai-detector/SKILL.md`; a test keeps them identical.

## License

MIT
