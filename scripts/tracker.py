#!/usr/bin/env python3
"""Prints the issue tracker the current repo uses and the conventions its CLI's --help does not tell you.

An `Issue tracker:` line in the repo's CLAUDE.md or AGENTS.md wins, then the `origin` host, then local files.
"""
import re
import subprocess
from pathlib import Path

DECK_ORIGIN = re.compile(r"gitlab\.atomity\.de[:/]atomity/")
COMMON = """\
- Target the user's own project: before the first create in a session, check it, and confirm when it isn't theirs.
- Closing: comment the explanation first, then close.
- Triage label for a fully specified ticket: `ready-for-agent`, or the project's own name for it; create it if missing."""
CONVENTIONS = {
    "deck": """\
Nextcloud Deck, through `deck` (run it bare for usage). Tickets are cards, `deck-<id>`.
- `deck edit <id> -d` replaces the description, so read it with `deck show` first.
- No native links or triage labels: put `Blocked by: deck-<id>, deck-<id>` and `Part of deck-<id>` at the top of the
  description. A ticket is unblocked once every blocker is done.
- Delivered: `deck done <id>`. Dropped: comment why, `deck archive <id>`, and update `Blocked by:` in the tickets it blocked.
- Branch `deck-<id>-<slug>`; the MR description links the card (`Closes #<n>` only closes GitLab issues).""",
    "github": """\
GitHub, through `gh`.
- Blocking: `gh issue create --blocked-by <n>,<n>` or `gh issue edit <child> --add-blocked-by <n>`. Parent: `--parent <n>`.
- Open blockers: `gh api repos/{owner}/{repo}/issues/<n> --jq .issue_dependencies_summary.blocked_by` (0: it can start).
- Issues and PRs share numbers: try `gh pr view <n>`, then `gh issue view <n>`.""",
    "gitlab": """\
GitLab, through `glab`.
- Blocking: `glab issue note <child> --message "/blocked_by #<n>"`; on the free tier, a `Blocked by: #<n>` line on top of the body.
- Parent: `Part of #<n>` on top of the body, plus `glab issue create --linked-issues <n> --link-type relates_to`.
- Issues and MRs are numbered separately.""",
    "local": """\
Local files: `tickets/<NN>-<slug>.md` in the feature folder, one ticket each, numbered from `01`.
- `Status:` near the top, `Blocked by:` listing numbers, comments appended under `## Comments`.""",
}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()


def declared(root):
    for name in ("CLAUDE.md", "AGENTS.md"):
        file = root / name
        if file.exists() and (line := re.search(r"^.*Issue tracker:.*$", file.read_text(), re.M)):
            return line.group(0).strip()
    return None


def named_first(line):
    """The known tracker a declaration starts with, or None: a later name may be a mirror or a former tracker."""
    match = re.search(rf"Issue tracker:\W*(?:(?:the|our|nextcloud)\s+)*({'|'.join(CONVENTIONS)})\b", line, re.I)
    return match[1].lower() if match else None


def detect(origin):
    if DECK_ORIGIN.search(origin):
        return "deck"
    if "github" in origin:
        return "github"
    if "gitlab" in origin:
        return "gitlab"
    return "local" if not origin else None


def main():
    root = git("rev-parse", "--show-toplevel")
    if root and (line := declared(Path(root))):
        known = named_first(line)
        print("\n".join([f"Declared by the repo: {line}", *([CONVENTIONS[known]] if known else []), COMMON]))
        return
    origin = git("remote", "get-url", "origin")
    kind = detect(origin)
    if kind is None:
        print(f"Unknown host ({origin}): ask the user once, and offer to record an `Issue tracker:` line in the repo's AGENTS.md.")
        return
    print(CONVENTIONS[kind] if kind in ("deck", "local") else f"{CONVENTIONS[kind]}\n{COMMON}")


if __name__ == "__main__":
    main()
