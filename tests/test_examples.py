import json
from pathlib import Path

import pytest

from round_table.validation import validate_artifact

EXAMPLES = [
    ("request", "examples/consolidate/request.json"),
    ("request", "examples/plan-review/request.json"),
    ("request", "examples/audit/request.json"),
    ("requirements", "examples/shared/requirements.json"),
    ("findings", "examples/shared/findings.json"),
    ("result", "examples/shared/result.json"),
]


@pytest.mark.parametrize(("schema_name", "path"), EXAMPLES)
def test_example_matches_protocol(schema_name: str, path: str) -> None:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_artifact(schema_name, value)
