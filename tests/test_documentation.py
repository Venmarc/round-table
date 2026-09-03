from pathlib import Path

ROOT = Path(__file__).parents[1]


def read_documentation(name: str) -> str:
    return " ".join((ROOT / name).read_text().lower().split())


def test_readme_documents_multi_provider_routing() -> None:
    readme = read_documentation("README.md")

    assert "named providers" in readme
    assert "ordered provider/model routes" in readme
    assert "concurrency limit for each provider" in readme
    assert "transport retries finish before route fallback" in readme
    assert "content repair remains on the selected route" in readme


def test_adapter_docs_document_route_and_retry_ownership() -> None:
    docs = read_documentation("docs/adapters.md")

    assert "top-level `providers`" in docs
    assert "top-level `policies`" in docs
    assert "each route names a `provider` and `model`" in docs
    assert "transport retries finish before the next route" in docs
    assert "repair call using the selected route" in docs


def test_roadmap_marks_routing_complete_and_context_work_pending() -> None:
    roadmap = read_documentation("docs/roadmap.md")

    roadmap = roadmap.lower()

    assert "named provider routing" in roadmap
    assert "per-profile ordered fallback policies" in roadmap
    assert "automatic context discovery" in roadmap
    assert "automatic chunking" in roadmap


def test_product_goals_define_the_four_user_paths() -> None:
    goals = read_documentation("docs/product-goals.md")

    assert "delegated installed review" in goals
    assert "agent-native round table" in goals
    assert "direct profile use" in goals
    assert "agent-assisted setup" in goals
    assert "synthesized" in goals
    assert "api key" in goals


def test_readme_and_roadmap_link_the_product_goals() -> None:
    readme = read_documentation("README.md")
    roadmap = read_documentation("docs/roadmap.md")

    assert "[product goals](docs/product-goals.md)" in readme
    assert "product goals" in roadmap
    assert "host integration" in roadmap


def test_readme_documents_the_opencode_delegated_review_skill() -> None:
    readme = read_documentation("README.md")

    assert "[opencode integration](integrations/opencode/)" in readme
    assert "round-table-review" in readme
    assert "explicit configuration path" in readme
    assert ".round-table/requests/" in readme
    assert "environment variable" in readme


def test_readme_documents_opencode_direct_profile_skills() -> None:
    readme = read_documentation("README.md")
    integration = read_documentation("integrations/opencode/README.md")

    for name in ("detail-hawk", "consistency-auditor", "edge-case-devil"):
        assert name in readme
        assert name in integration
    assert "natural-language findings" in integration
    assert "not a complete round table review" in integration
    assert "approved source material" in integration
    assert "provider and endpoint" in integration
    assert "api key" in integration


def test_roadmap_marks_direct_opencode_profiles_complete() -> None:
    roadmap = read_documentation("docs/roadmap.md").lower()

    assert "opencode delegated review skill is complete" in roadmap
    assert "direct profile skills are complete" in roadmap
    assert "subagent" in roadmap
    assert "remain pending" in roadmap
