# Research notes for v6 (December 2026)

Everything below was read for the v6 update on 11 December 2026. Each line is a summary in our own words; check the source before quoting a number. Treat vendor and marketing sources as weaker than papers.

## How current models write

| Source | What it found | Used in v6 for |
|---|---|---|
| Desai et al., "Frontier models need only one text to unmask its human or AI author", arXiv 2611.26216 (Dec 2026) | Zero-shot frontier LLMs detect AI text at ~94-97%, close to trained detectors. Lab attribution ~60% overall, ~98% for OpenAI/Anthropic/Google texts, exact model only ~11%. Kimi/GLM text often attributed to Claude. Lab cues: GPT hedges and flags evidence gaps, aphoristic lines, curly quotes, no Oxford comma; Claude gives opposing views a fair hearing, dry wit, quiet endings, spaced dashes, "and" chains; Gemini stacks adjectives, intensifiers, clichés, invents named sources and datelines in news, mixes quote styles. | Model Fingerprints, "lab not model" rule, unverified-source flag |
| Ko et al., "Who's Behind the Text? Robust Model Authorship Attribution" (ATLAS), arXiv 2610.19583 | Attribution stays strong in-distribution but drops under model-version shift (84%) and joint domain+version shift (74%). MiniMax, Kimi and GLM resemble Claude; DeepSeek resembles GPT. Mistral output shortest. | Open-weight lab guidance, version-drift caveat |
| Sun et al., "Idiosyncrasies in Large Language Models", arXiv 2502.12150 (2025) | 97% five-way classification of ChatGPT/Claude/Grok/Gemini/DeepSeek. ChatGPT: "certainly", "such as", "overall", bold in lists, headers. Claude: "according to", "based on", fewer function words, plain bullets. Gemini/Gemma: italics, "let me", "know if". Llama: "including", "such as". Paraphrase and translation keep ~91% accuracy; summarization drops to ~58%. | Phrase tells, function-word note, residue note on summaries |
| Russell et al., "StoryScope", arXiv 2604.03136 (2026) | AI fiction states its theme (77% vs 52%), tidy linear plots, few subplots, emotion through bodily sensation (81% vs 38%), smell imagery, few real-world references. Per-lab narrative habits for Claude, GPT, Gemini, DeepSeek, Kimi. | Fiction & narrative tells |
| Graphite study via VentureBeat (30 Sep 2026), Gizmodo (2 Oct), Inc. (5 Oct) | 10,000 matched topics, ten models. Opus 5.5 em-dashes down 99% vs Opus 5; GPT-6 Astra down 95% vs GPT-5. Opus 5.5 tells: "this matters", "why X matters", "looking ahead", "adds another layer", dependable, quietly, steady. Astra: "does not establish", "not necessarily". ~65% of tells are unique to one family. Marketing-company source. | Tier 1b vocabulary, em-dash demotion |
| The Economist, AI writing analysis (30 Jul 2026) | ~56,000 sentences vs ChatGPT, Claude, Gemini, Grok. Em-dash overuse is outdated (ChatGPT fewest, only Claude above human rate). AI uses more Latinate suffixes, fewer commas/semicolons/parentheses, longer sentences, "and" most overused, few expert quotes. | Punctuation profile, no-quotes flag |
| Freeburg, "The Last Fingerprint", arXiv 2603.27006 (Mar 2026) | Em-dashes are markdown leaking into prose; persist under markdown suppression; Llama produces none. | Em-dash context |
| Nakajima & Mizuno, arXiv 2610.11599 (via Pebblous, Nov 2026) | Detectors trained on one model generation can collapse on the next (e.g. 3.8% detection on an early Meta Muse version). Vocabulary divergence predicts the failure. | New-model drift band, "cannot do" list |

## Watermarking

| Source | What it found |
|---|---|
| Google, SynthID Text developer docs | Keyed logits processor; detector needs the private configuration; open-source implementation in Hugging Face Transformers. Weaker on factual text, thorough rewrites and translation. |
| Omidi, Dong & Wang, arXiv 2603.03410 (Mar 2026) | Theoretical analysis of SynthID-Text; the mean score is fragile and a "layer inflation" attack defeats it; the Bayesian score is more robust. |
| Anthropic, "Claude text watermark" (14 Aug 2026, updated 1 Sep) | SynthID-Text based, token-level, no hidden characters, global, models released after 2 Aug 2026 (first: Fable 5.1, Mythos 5.1). Detection API in private preview for regulators, media, researchers, educators. Light edits survive; full rewrite removes; factual text and exact code carry little. Absence doesn't prove human writing. |
| TechCrunch on OpenAI textGrain (5 Oct 2026) | Keyed token-level watermark for ChatGPT and Codex in the EU; API opt-in elsewhere. Detector limited to approved researchers. 10% synonym swap dropped detection ~92% → ~66%. |
| European Commission, Code of Practice on transparency of AI-generated content (10 Jun 2026) and FAQ | Article 50 marking obligations apply from 2 Aug 2026; systems already on the market have until 2 Dec 2026. |
| NewsBytes on Rumi Technologies finding (2025) | Narrow no-break spaces (U+202F) in ChatGPT o3/o4-mini output; not confirmed by OpenAI as a watermark. |
| AWS Security Blog, Unicode character smuggling | Unicode tag block U+E0000-E007F can carry invisible ASCII. |
| SEO Roundtable (Oct 2026) | `utm_source=chatgpt.com` briefly disappeared from ChatGPT links after GPT-6, then returned (a bug). |

## Takeaway for the skill

Character-level marks are checkable and the scanner checks them. Provider watermarks are not checkable without the provider, and the skill must say so every time instead of guessing.
