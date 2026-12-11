# Decision 0001: What "watermark detection" means in this skill

**Date:** 2026-12-11
**Status:** Accepted

## Context

Lao asked for a way to detect AI watermarking. As of December 2026, Google (SynthID Text), Anthropic (Claude watermark, built on SynthID-Text) and OpenAI (textGrain) embed keyed, token-level watermarks. They live in word choice, not characters, and only the provider's detector with the secret key can test for them. Third parties can't verify or rule them out from text alone.

Separately, text can carry character-level marks: zero-width characters, narrow no-break spaces, Unicode tag characters, variation-selector payloads, homoglyphs. These are visible to a script.

## Decision

1. The skill checks character-level marks and provenance residue with `scripts/scan_text.py` and decodes hidden payloads as quoted data.
2. The skill always states that provider watermarks were not checkable, and never claims to have found or ruled one out.
3. The skill never explains how to remove or defeat watermarks or hidden characters. It stays a scorer.

## Consequences

Users get a real, reproducible hidden-character check and an honest statement of the limit. If a provider ever publishes a public detector, add it as an optional step here.
