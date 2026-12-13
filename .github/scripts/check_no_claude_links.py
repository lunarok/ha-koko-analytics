"""Fail if text read from stdin links to a Claude conversation.

Rejects Claude conversation URLs (`claude.ai/code/<session or project>`) and
`Claude-Session:` trailers, which must never appear in PR titles, PR bodies
or commit messages of this repository. The bare product link
`https://claude.ai/code` is not a conversation and is allowed.
"""

import re
import sys

FORBIDDEN = re.compile(
    r"claude\.ai/code/[\w-]|^\s*Claude-Session:", re.IGNORECASE | re.MULTILINE
)


def main() -> int:
    """Scan stdin and report every offending line."""
    label = sys.argv[1] if len(sys.argv) > 1 else "text"
    found = False
    for number, line in enumerate(sys.stdin.read().splitlines(), start=1):
        if FORBIDDEN.search(line):
            print(f"::error::{label}, line {number}: link to a Claude conversation")
            found = True
    if found:
        print("Remove claude.ai/code/... links and Claude-Session lines (CLAUDE.md).")
        return 1
    print(f"{label}: no Claude conversation link found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
