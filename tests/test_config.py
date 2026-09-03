from pathlib import Path

import pytest

from round_table import config as config_module
from round_table.config import ConfigLoadError, load_config
from round_table.validation import ProtocolValidationError


def test_loads_example_configuration() -> None:
    config = load_config(Path("round-table.example.yaml"))

    assert config["protocol_version"] == "1.1"
    assert config["providers"]["primary"]["type"] == "openai-compatible"
    assert config["profiles"]["extractor"]["required"] is True


def test_rejects_unknown_configuration_keys(tmp_path: Path) -> None:
    path = tmp_path / "round-table.yaml"
    path.write_text("protocol_version: '1.0'\nunknown: true\n", encoding="utf-8")

    with pytest.raises(ProtocolValidationError, match="unknown"):
        load_config(path)


def test_rejects_non_mapping_yaml(tmp_path: Path) -> None:
    path = tmp_path / "round-table.yaml"
    path.write_text("- not\n- a\n- mapping\n", encoding="utf-8")

    with pytest.raises(ConfigLoadError, match="mapping"):
        load_config(path)


def test_runtime_config_rejects_unknown_generation_transport_keys() -> None:
    config = load_config(Path("round-table.example.yaml"))
    config["profiles"]["extractor"]["generation"]["messages"] = []

    with pytest.raises(ConfigLoadError, match="messages"):
        config_module.validate_runtime_config(config)
