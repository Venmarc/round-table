from pathlib import Path

import yaml

ROOT = Path(__file__).parents[1]
INTEGRATION = ROOT / "integrations" / "opencode"
SKILL = INTEGRATION / "round-table-review" / "SKILL.md"


def read_skill():
    text = SKILL.read_text()
    _, frontmatter, body = text.split("---", 2)
    return yaml.safe_load(frontmatter), body


def test_opencode_skill_has_discoverable_frontmatter():
    frontmatter, _ = read_skill()

    assert frontmatter["name"] == "round-table-review"
    assert frontmatter["description"].startswith("Use when")
    assert "OpenCode" in frontmatter["description"]


def test_opencode_skill_uses_the_existing_artifact_and_cli_contract():
    _, body = read_skill()

    assert ".round-table/requests/<request-id>.json" in body
    assert "round-table review --config <config-path> --request <request-path>" in body
    assert "explicit configuration path" in body.lower()
    assert "Do not search" in body


def test_opencode_skill_reports_partial_and_missing_results():
    _, body = read_skill()

    assert "exit code `2`" in body
    assert "read the Markdown report" in body
    assert "missing report" in body.lower()
    assert "role failures" in body.lower()
    assert "omitted sources" in body.lower()


def test_opencode_skill_defines_the_complete_delegated_flow():
    _, body = read_skill()
    body = " ".join(body.lower().split())

    for term in (
        "review instruction",
        "approved source material",
        "request artifact",
        "round-table review",
        "synthesized report",
        "markdown report",
        "json artifact",
    ):
        assert term in body

    assert "do not claim completion" in body


def test_opencode_skill_keeps_credentials_out_of_chat_and_files():
    _, body = read_skill()

    assert "environment variable" in body
    assert "Never ask the user to paste an API-key value into chat" in body
    assert "Never write credentials" in body
    assert "approved the provider and endpoint" in body
    assert "Do not print environment values" in body


def test_opencode_integration_documents_installation_and_scope():
    overview = (INTEGRATION / "README.md").read_text()
    skill_readme = (SKILL.parent / "README.md").read_text()

    assert "round-table-review" in overview
    assert "copy" in skill_readme.lower() or "link" in skill_readme.lower()
    assert "direct profile" in overview.lower()
    assert "subagent" in overview.lower()
