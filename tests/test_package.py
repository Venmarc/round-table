import round_table


def test_package_exposes_version() -> None:
    assert round_table.__version__ == "0.1.0"
