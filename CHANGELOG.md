# Changelog

## v6.0.0 (2026-12-11)

- New Watermark & Provenance Check backed by `ai-detector/scripts/scan_text.py`: hidden Unicode characters, decoded tag-character and variation-selector payloads, homoglyphs, AI `utm_source` tags, ChatGPT citation artifacts, assistant boilerplate. States that SynthID / Claude / textGrain watermarks are not checkable without the provider.
- Model fingerprints rebuilt per lab (OpenAI, Anthropic, Google, Meta, DeepSeek, Claude-distilled open models, Qwen/Mistral/xAI) from 2025-2026 studies, with dates. Lab-level attribution only.
- Em-dash demoted to a weak, version-dependent signal.
- New 2026 tells: stated significance ("this matters"), punctuation profile, Latinate noun stacks, missing expert quotes, unverified named sources.
- Fiction narrative tells (StoryScope).
- Restored v4 features that v5 dropped: Humanized-AI Residue, trailing thoughts, perfection penalty, student-weighted persona panel, translated-text guard, punctuation fingerprints.
- New-model drift band (+5%).
- Tests (pytest) for the scanner and the skill file; docs in `docs/`.

## v5.0.0 (2026, saved skill only, not previously pushed)

- Discourse Uniformity layer, function-word stylometry, preprocessing for homoglyphs and zero-width characters, content-type routing, calibrated probability with confidence band and abstain rule.

## v4.0.0 (2026-06)

- Perfection bias, contraction absence, trailing thoughts, Humanized-AI Residue, punctuation fingerprints, student-weighted personas, confidence band.
