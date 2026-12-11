"""Tests for ai-detector/scripts/scan_text.py (deterministic pre-scan)."""

import json

import pytest
import scan_text as st

# ---------- hidden characters / character-level marks ----------


def test_clean_text_has_no_hidden_chars():
    assert st.find_hidden_chars("Plain ASCII text, nothing hidden.") == []


@pytest.mark.parametrize(
    "cp,category",
    [
        (0x200B, "zero-width"),
        (0x200C, "zero-width"),
        (0x200D, "zero-width"),
        (0x2060, "zero-width"),
        (0x202F, "unusual-space"),
        (0x00A0, "unusual-space"),
        (0x2009, "unusual-space"),
        (0x00AD, "soft-hyphen"),
        (0x202E, "bidi-control"),
        (0x2066, "bidi-control"),
        (0xE0041, "tag-character"),
        (0xFE0F, "variation-selector"),
        (0xE0100, "variation-selector"),
    ],
)
def test_hidden_char_categories(cp, category):
    text = "word" + chr(cp) + "word"
    found = st.find_hidden_chars(text)
    assert len(found) == 1
    assert found[0]["codepoint"] == f"U+{cp:04X}"
    assert found[0]["category"] == category
    assert found[0]["count"] == 1


def test_leading_bom_is_ignored_but_inner_bom_is_flagged():
    assert st.find_hidden_chars("\ufeffHello world") == []
    found = st.find_hidden_chars("Hello\ufeffworld")
    assert found and found[0]["category"] == "zero-width"


def test_counts_repeated_chars():
    found = st.find_hidden_chars("a\u202fb\u202fc\u202fd")
    assert found[0]["count"] == 3


def test_decode_tag_payload():
    hidden = "".join(chr(0xE0000 + ord(c)) for c in "AI")
    assert st.decode_tag_payload("visible" + hidden + " text") == "AI"
    assert st.decode_tag_payload("nothing here") == ""


def test_decode_variation_selector_payload():
    # Byte b -> VS1..VS16 (U+FE00+b) for b<16, else VS17.. (U+E0100+b-16)
    def enc(data: bytes) -> str:
        out = []
        for b in data:
            out.append(chr(0xFE00 + b) if b < 16 else chr(0xE0100 + b - 16))
        return "".join(out)

    text = "\U0001f600" + enc(b"hi")
    assert st.decode_variation_selector_payload(text) == "hi"
    # an ordinary emoji presentation selector is not a payload
    assert st.decode_variation_selector_payload("\u2764\ufe0f love") == ""


def test_homoglyphs_detects_mixed_script_word():
    # Cyrillic 'а' (U+0430) inside a Latin word
    hits = st.find_homoglyphs("This is а test of pаper.")
    words = [h["word"] for h in hits]
    assert "pаper" in words


def test_homoglyphs_ignores_real_cyrillic_words():
    assert st.find_homoglyphs("Привет world") == []


# ---------- provenance / chatbot residue ----------


def test_utm_ai_source_detected():
    text = "See https://example.com/page?utm_source=chatgpt.com for details."
    hits = st.find_provenance(text)
    assert any(
        h["type"] == "ai-utm-source" and "chatgpt.com" in h["match"] for h in hits
    )


def test_non_ai_utm_not_flagged():
    hits = st.find_provenance("https://example.com/?utm_source=newsletter")
    assert not any(h["type"] == "ai-utm-source" for h in hits)


@pytest.mark.parametrize(
    "snippet",
    [
        ":contentReference[oaicite:0]{index=0}",
        "citeturn0search3",
        "\u3010" + "4:2\u2020source" + "\u3011",
    ],
)
def test_chatgpt_citation_artifacts(snippet):
    hits = st.find_provenance("Some claim " + snippet + " here.")
    assert any(h["type"] == "chatbot-citation-artifact" for h in hits)


@pytest.mark.parametrize(
    "snippet",
    [
        "As an AI language model, I cannot",
        "Certainly! Here's a summary",
        "I hope this helps!",
        "Would you like me to expand on",
        "as of my knowledge cutoff",
    ],
)
def test_chatbot_residue(snippet):
    hits = st.find_provenance(snippet)
    assert any(h["type"] == "chatbot-residue" for h in hits)


# ---------- stylometrics ----------

SAMPLE = (
    "I missed the bus again. It was raining, obviously, because of course it was. "
    "So I walked.\n\n"
    "By the time I got to school the first period had already started and Mr. Ruiz "
    "gave me that look he gives everyone, the tired one."
)


def test_stylometrics_basic_counts():
    m = st.stylometrics(SAMPLE)
    assert m["words"] == len(SAMPLE.split())
    assert m["sentences"] == 4
    assert m["paragraphs"] == 2
    assert m["sentence_length_sd"] > 0
    assert 0 <= m["opening_diversity"] <= 1
    assert 0 <= m["function_word_ratio"] <= 1


def test_em_dash_rate_per_1000():
    text = ("word " * 98) + "a\u2014b"  # 99 whitespace tokens incl. 'a\u2014b'
    m = st.stylometrics(text)
    assert m["em_dashes_per_1000"] == pytest.approx(1000 / 99, rel=0.01)


def test_stylometrics_empty_text():
    m = st.stylometrics("")
    assert m["words"] == 0 and m["sentences"] == 0


# ---------- per-lab tells ----------


def test_lab_tells_anthropic_phrase():
    res = st.lab_tells(
        "This matters because the plan is dependable. Looking ahead, the team adds another layer."
    )
    assert res["anthropic"]["hits"]
    assert res["anthropic"]["per_1000_words"] > 0


def test_lab_tells_openai_phrase():
    res = st.lab_tells(
        "The data does not establish causation, and it is not necessarily true."
    )
    assert res["openai"]["hits"]


def test_lab_tells_covers_major_labs():
    res = st.lab_tells("hello")
    for lab in ["openai", "anthropic", "google", "meta", "deepseek", "xai"]:
        assert lab in res


# ---------- full scan + watermark honesty ----------


def test_scan_reports_statistical_watermarks_as_uncheckable():
    rep = st.scan("Just some ordinary words written by a person on a Tuesday.")
    wm = rep["watermark"]
    assert wm["statistical_watermark_checkable"] is False
    names = " ".join(wm["provider_watermarks"]).lower()
    assert "synthid" in names and "openai" in names and "anthropic" in names
    assert wm["character_level_marks_found"] is False


def test_scan_flags_character_marks():
    rep = st.scan("Hello\u200bworld and more\u202fwords")
    assert rep["watermark"]["character_level_marks_found"] is True
    assert rep["hidden_chars"]


def test_scan_never_returns_rewritten_text():
    rep = st.scan("Hello\u200bworld")
    assert "cleaned_text" not in rep and "rewritten" not in json.dumps(rep).lower()


def test_cli_json(tmp_path, capsys):
    p = tmp_path / "t.txt"
    p.write_text("Hello\u200bworld. This matters.", encoding="utf-8")
    rc = st.main([str(p), "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["hidden_chars"][0]["codepoint"] == "U+200B"


def test_cli_stdin(monkeypatch, capsys):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("plain text here"))
    rc = st.main(["-"])
    assert rc == 0
    assert "Watermark" in capsys.readouterr().out
