"""The French translation covers every English string."""

import json
from pathlib import Path

INTEGRATION = Path(__file__).parents[1] / "custom_components" / "koko_analytics"


def _load(name: str) -> dict:
    return json.loads((INTEGRATION / name).read_text(encoding="utf-8"))


def _keys(data: dict, prefix: str = "") -> set[str]:
    keys = set()
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        keys |= _keys(value, path) if isinstance(value, dict) else {path}
    return keys


def test_english_matches_strings() -> None:
    """translations/en.json is generated from strings.json."""
    assert _load("translations/en.json") == _load("strings.json")


def test_french_is_complete() -> None:
    """Every label, description and message exists in French."""
    english = _keys(_load("strings.json"))
    french = _keys(_load("translations/fr.json"))
    assert english - french == set(), "missing in fr.json"
    assert french - english == set(), "unknown in fr.json"
