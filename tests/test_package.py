import round_table
from round_table.profiles import load_profile
from round_table.validation import load_schema


def test_package_exposes_version() -> None:
    assert round_table.__version__ == "0.1.0"


def test_package_exposes_all_resources() -> None:
    for name in (
        "config",
        "request",
        "requirements",
        "findings",
        "result",
        "synthesis",
    ):
        assert load_schema(name)["type"] == "object"
    for name in (
        "detail-hawk",
        "consistency-auditor",
        "edge-case-devil",
        "synthesizer",
    ):
        assert load_profile(name).prompt
