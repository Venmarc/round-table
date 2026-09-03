import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
INTEGRATION_ROOT = ROOT / "integrations" / "opencode"
PROFILE_ROOT = ROOT / "src" / "round_table" / "profiles"

EXPECTED = {
    "round-table-detail-hawk": ("detail-hawk", "detail-hawk.md"),
    "round-table-consistency-auditor": (
        "consistency-auditor",
        "consistency-auditor.md",
    ),
    "round-table-edge-case-devil": ("edge-case-devil", "edge-case-devil.md"),
}


def read_skill(directory):
    return (INTEGRATION_ROOT / directory / "SKILL.md").read_text()


def skill_body(text):
    return text.split("---", 2)[-1].lower()


def test_three_direct_profile_skills_have_valid_frontmatter():
    for directory, (name, _) in EXPECTED.items():
        text = read_skill(directory)
        frontmatter = text.split("---", 2)[1]
        expected_name = re.escape(directory.removeprefix("round-table-"))
        assert re.search(rf"^name:\s*{expected_name}$", frontmatter, re.MULTILINE)
        description = re.search(r"^description:\s*(.+)$", frontmatter, re.MULTILINE)
        assert description
        assert description.group(1).startswith("Use when")
        assert name in text


def test_each_skill_binds_to_exactly_one_packaged_prompt():
    manifest = json.loads((PROFILE_ROOT / "manifest.json").read_text())
    for directory, (name, prompt) in EXPECTED.items():
        body = skill_body(read_skill(directory))
        assert body.count(f"src/round_table/profiles/{prompt}") == 1
        assert prompt == manifest[name]["prompt"]
        assert "synthesizer.md" not in body


def test_direct_profile_skills_define_natural_language_findings():
    required_terms = (
        "natural-language",
        "evidence",
        "uncertainty",
        "source path",
        "source id",
        "quote",
    )
    for directory in EXPECTED:
        body = skill_body(read_skill(directory))
        for term in required_terms:
            assert term in body


def test_direct_profile_skills_distinguish_single_profile_from_full_review():
    for directory in EXPECTED:
        body = skill_body(read_skill(directory))
        assert "single-profile review" in body
        assert "not a complete round table review" in body
        assert "not a full panel synthesis" in body


def test_direct_profile_skills_require_approved_sources_and_protect_credentials():
    required_terms = (
        "approved source material",
        "provider and endpoint approval",
        "api key",
        "do not invent evidence",
        "do not invent",
        "requirement ids",
    )
    for directory in EXPECTED:
        body = skill_body(read_skill(directory))
        for term in required_terms:
            assert term in body


def test_opencode_docs_link_the_direct_profile_skills():
    text = (INTEGRATION_ROOT / "README.md").read_text().lower()
    for name in ("detail-hawk", "consistency-auditor", "edge-case-devil"):
        assert name in text
    assert "natural-language" in text
    assert "not a complete round table review" in text
