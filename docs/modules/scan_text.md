# Module: `ai-detector/scripts/scan_text.py`

Deterministic pre-scan the skill runs before scoring. Standard library only (Python 3.10+).

## Usage

```bash
python3 ai-detector/scripts/scan_text.py essay.txt          # readable report
python3 ai-detector/scripts/scan_text.py essay.txt --json   # JSON for the skill
cat essay.txt | python3 ai-detector/scripts/scan_text.py -  # stdin
```

## Functions

| Function | Returns |
|---|---|
| `find_hidden_chars(text)` | One entry per hidden/unusual code point: code point, name, category (`zero-width`, `unusual-space`, `soft-hyphen`, `bidi-control`, `tag-character`, `variation-selector`), count, first index, note. Skips a leading BOM, emoji presentation selectors and emoji ZWJ sequences. |
| `decode_tag_payload(text)` | ASCII message hidden in Unicode tag characters, or `""`. |
| `decode_variation_selector_payload(text)` | Bytes hidden as runs of variation selectors (VS1-16 = 0-15, VS17-256 = 16-255), or `""`. |
| `find_homoglyphs(text)` | Words mixing Latin with Cyrillic or Greek letters. |
| `find_provenance(text)` | AI `utm_source` tags, ChatGPT citation artifacts (`oaicite`, `turn0search`, `【…†…】`), assistant boilerplate. |
| `stylometrics(text)` | Word/sentence/paragraph counts, sentence-length mean and SD, opening diversity, function-word ratio, paragraph-length CV, em-dash/semicolon/parenthesis/comma rates per 1000 words, quote styles. |
| `lab_tells(text)` | Per-lab phrase hits and rate per 1000 words, with the source of each list. |
| `scan(text)` | All of the above plus a `watermark` block whose `statistical_watermark_checkable` is always `False`. |

## Guarantees

- Never returns a modified copy of the input (tested).
- Never claims to detect SynthID, Claude or textGrain watermarks (tested).

## Tests

`python3 -m pytest -q` from the repo root. See `tests/test_scan_text.py`.
