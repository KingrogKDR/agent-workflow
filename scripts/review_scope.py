#!/usr/bin/env python3
"""Pins what a review covers: review_scope.py <fixed-point> [<head>]

Prints the diff command, commits, reviewable size, spec, issue references and standards files, then the
mechanical findings, so reviewers spend their reading on judgement. Exits 1 when the fixed point does not
resolve or the diff is empty.
"""
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "hooks"))
from guard import SHORTCUT_MARKERS, UNLINKED_TODO  # noqa: E402  (needs the path above)

FEATURES = Path.home() / "Documents/Obsidian/features"
STANDARDS = ("CODING_STANDARDS.md", "CONTRIBUTING.md", "AGENTS.md", "CLAUDE.md", "docs/CODING_STANDARDS.md")
UNREVIEWED = re.compile(r"(^|/)(vendor|node_modules|__snapshots__)/|\.snap$|\.min\.\w+$|(^|/)(package-lock\.json|npm-shrinkwrap\.json|go\.sum"
                        r"|[\w.-]*[.-]lock(\.\w+)?)$")
GENERATED = re.compile(r"Code generated .* DO NOT EDIT|@generated")
CONVENTIONAL_COMMIT = re.compile(r"^(feat|fix|docs|chore|refactor|test|ci|build|perf|style|revert)(\([^)]*\))?!?: \S")
STYLE_SAMPLE = 100  # earlier commits read to learn the repo's message style
MAX_GATE_LINES = 400
MAX_FILE_LINES = 1000
COMMENTED_CODE = re.compile(r"^\s*(//|#)\s*(if\s*\(.*|for\s*\(.*|return\b.*;|(const|let|var|func|def|import)\s+\w+.*[({=;:].*|[\w.]+\(.*\);?)\s*$")


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def content(head, path):
    """The file at that commit, or empty when the change deleted it."""
    result = subprocess.run(["git", "show", f"{head}:{path}"], capture_output=True)
    return result.stdout.decode(errors="replace") if result.returncode == 0 else ""


def is_generated(head, path):
    if "set" in git("check-attr", "linguist-generated", "linguist-vendored", "--", path).replace("unset", "").split():
        return True
    return bool(GENERATED.search(content(head, path)[:2000]))


def reviewable(diff_range, head):
    """(path, changed lines) for each file a person must read; pure renames count zero."""
    files = []
    entries = iter(git("diff", "-M", "--numstat", "-z", diff_range).split("\0"))
    for entry in entries:
        if not (match := re.match(r"(\d+|-)\t(\d+|-)\t(.*)", entry, re.S)):
            continue
        path = match[3] or (next(entries), next(entries))[1]  # A rename lists its old and new path as the next two entries.
        if match[1] == "-":  # A binary file.
            continue
        if not UNREVIEWED.search(path) and not is_generated(head, path):
            files.append((path, int(match[1]) + int(match[2])))
    return files


def added_lines(diff_range):
    path, number = "", 0
    for line in git("diff", "-U0", diff_range).splitlines():
        if line.startswith("+++ "):
            path = line[6:]
        elif hunk := re.match(r"@@ -\S+ \+(\d+)", line):
            number = int(hunk[1])
        elif line.startswith("+"):
            yield path, number, line[1:]
            number += 1


def mechanical_findings(diff_range, head, files):
    found = []
    names = {path for path, _ in files}
    for path, number, text in added_lines(diff_range):
        if path not in names or path.endswith((".md", ".txt", ".rst")):
            continue
        marker = SHORTCUT_MARKERS.get(Path(path).suffix)
        if UNLINKED_TODO.search(text):
            found.append(f"{path}:{number}: TODO without an issue link")
        if marker and re.search(marker, text):
            found.append(f"{path}:{number}: type or lint suppression: {text.strip()[:80]}")
        if COMMENTED_CODE.match(text):
            found.append(f"{path}:{number}: commented-out code: {text.strip()[:80]}")
    for path, changed in files:
        lines = len(content(head, path).splitlines())
        if lines > MAX_FILE_LINES >= lines - changed:
            found.append(f"{path}: grew past {MAX_FILE_LINES} lines ({lines})")
    return found


def commit_style_findings(fixed, head):
    """Subjects that break Conventional Commits, in a repo where most earlier ones follow it."""
    earlier = git("log", f"-{STYLE_SAMPLE}", "--no-merges", "--format=%s", fixed).splitlines()
    if 2 * sum(bool(CONVENTIONAL_COMMIT.match(s)) for s in earlier) <= len(earlier):
        return []
    subjects = git("log", "--no-merges", "--format=%h %s", f"{fixed}..{head}").splitlines()
    return [f"commit {s}: not a Conventional Commits subject" for s in subjects if not CONVENTIONAL_COMMIT.match(s.split(" ", 1)[1])]


def specs(branch):
    words = set(re.findall(r"[a-z]{4,}", branch.lower())) - {"feat", "deck", "chore", "refactor"}
    folders = [f for f in FEATURES.glob("*") if words & set(re.findall(r"[a-z]{4,}", f.name.lower()))]
    return [str(f / name) for f in folders for name in ("spec.md", "STATE.md") if (f / name).exists()]


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    fixed, head = sys.argv[1], (sys.argv[2:] or ["HEAD"])[0]
    for ref in (fixed, head):
        git("rev-parse", "--verify", f"{ref}^{{commit}}")
    diff_range = f"{fixed}...{head}"
    files = reviewable(diff_range, head)
    if not git("diff", "--name-only", diff_range).strip():
        sys.exit(f"No changes in {diff_range}.")
    commits = git("log", f"{fixed}..{head}", "--oneline").strip()
    size = sum(changed for _, changed in files)
    references = sorted(set(re.findall(r"(?<![\w&])[#!]\d+|\bdeck-\d+", git("log", f"{fixed}..{head}", "--format=%B"))))
    findings = mechanical_findings(diff_range, head, files) + commit_style_findings(fixed, head)
    sections = {
        "Diff": f"git diff {diff_range}",
        "Commits": commits,
        "Size": f"{size} lines to review in {len(files)} files, {'over' if size > MAX_GATE_LINES else 'within'} the "
                f"{MAX_GATE_LINES}-line gate (without vendored, generated, lock, snapshot and binary files)",
        "Spec candidates": "\n".join(specs(git("branch", "--show-current").strip())) or "none by branch name",
        "Issue references": " ".join(references) or "none",
        "Standards": "\n".join([str(REPO_ROOT / "skills/CODE-STYLE.md"), *(s for s in STANDARDS if Path(s).exists())]),
        "Mechanical findings": "\n".join(findings) or "none",
    }
    print("\n\n".join(f"## {name}\n{body}" for name, body in sections.items()))


if __name__ == "__main__":
    main()
