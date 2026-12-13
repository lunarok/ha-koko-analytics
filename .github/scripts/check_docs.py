"""Fail unless a PR keeps the English and French docs and notes in step.

Usage: python check_docs.py <changed-files-file>, with the PR body in the
PR_BODY environment variable.

Rules (see CLAUDE.md):
- README.md and README.fr.md change together; so do CHANGELOG.md and
  CHANGELOG.fr.md.
- A PR that changes the integration or the card adds a changelog entry.
- strings.json changes go with translations/en.json and translations/fr.json.
- The PR body, used as release notes, has a French section ("## Français").
"""

import os
import sys

PAIRS = (("README.md", "README.fr.md"), ("CHANGELOG.md", "CHANGELOG.fr.md"))
CODE_PREFIXES = ("custom_components/", "frontend/src/")
STRINGS = "custom_components/koko_analytics/strings.json"
TRANSLATIONS = (
    "custom_components/koko_analytics/translations/en.json",
    "custom_components/koko_analytics/translations/fr.json",
)
FRENCH_HEADING = "## Français"


def main() -> int:
    """Check the changed files and the PR body."""
    with open(sys.argv[1], encoding="utf-8") as file:
        changed = {line.strip() for line in file if line.strip()}
    body = os.environ.get("PR_BODY", "")
    errors: list[str] = []

    for english, french in PAIRS:
        if (english in changed) != (french in changed):
            errors.append(f"{english} and {french} must be updated together.")
    if (
        any(path.startswith(CODE_PREFIXES) for path in changed)
        and not {
            "CHANGELOG.md",
            "CHANGELOG.fr.md",
        }
        <= changed
    ):
        errors.append("Code changed: add an entry to CHANGELOG.md and CHANGELOG.fr.md.")
    if STRINGS in changed and not set(TRANSLATIONS) <= changed:
        errors.append("strings.json changed: update translations/en.json and fr.json.")
    if FRENCH_HEADING not in body:
        errors.append(
            f"The PR body (release notes) needs a '{FRENCH_HEADING}' section."
        )

    for error in errors:
        print(f"::error::{error}")
    if errors:
        print("Docs, notes and labels are kept in English and French (CLAUDE.md).")
        return 1
    print("English and French docs and notes are in step.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
