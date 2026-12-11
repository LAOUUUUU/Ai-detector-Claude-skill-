"""Structural checks on the skill file itself."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "ai-detector" / "SKILL.md"


def _text():
    return SKILL.read_text(encoding="utf-8")


def test_frontmatter_name_and_description():
    t = _text()
    assert t.startswith("---\n")
    head = t.split("---", 2)[1]
    assert "name: ai-detector" in head
    assert "description:" in head
    # Claude skill descriptions are capped at 1024 chars
    desc = head.split("description:", 1)[1]
    assert len(" ".join(desc.split())) <= 1024


def test_root_copy_matches_canonical():
    assert (ROOT / "SKILL.md").read_text(encoding="utf-8") == _text()


@pytest.mark.parametrize(
    "heading",
    [
        "Watermark & Provenance Check",
        "Model Fingerprints",
        "Humanized-AI Residue",
        "False Positive Awareness",
        "What This Skill Cannot Do",
    ],
)
def test_required_sections(heading):
    assert heading in _text()


def test_detection_only():
    t = _text().lower()
    assert "detection only" in t
    assert "does not rewrite" in t or "do not rewrite" in t


def test_mentions_scanner_script():
    assert "scripts/scan_text.py" in _text()
