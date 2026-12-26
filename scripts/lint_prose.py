#!/usr/bin/env python3
"""Lints every document an agent loads: budgets, dead links, dead rule references, skill metadata and the README table.

Exits 1 with one line per problem.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_AGENTS_WORDS = 40
MAX_ALWAYS_LOADED_WORDS = 350  # AGENTS.md plus the descriptions of model-invoked skills: paid on every session
MAX_DESCRIPTION_WORDS = 25
MAX_BODY_WORDS = 400
# Bodies over the limit when it became a check. Lower or remove an entry when its skill shrinks; never raise one.
OVER_LIMIT = {}


def frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return (match[1], text[match.end():]) if match else ("", text)


def without_code(text):
    return re.sub(r"```.*?```", "", text, flags=re.S)


def rule_names(root):
    coding = root / "skills/coding/SKILL.md"
    return {label.rstrip(".") for label in re.findall(r"\*\*([^*]+)\*\*", coding.read_text())} if coding.exists() else set()


def lint(root):
    agents = (root / "AGENTS.md").read_text()
    readme = (root / "README.md").read_text()
    rules = rule_names(root)
    problems, always_loaded, skills = [], len(agents.split()), {}
    ignored = {"synced", ".trash"}
    documents = [root / "AGENTS.md", root / "adapters/agy/rules.md",
                 *(p for p in sorted((root / "skills").rglob("*.md")) if not ignored & set(p.relative_to(root / "skills").parts))]
    for path in documents:
        name, text = str(path.relative_to(root)), path.read_text()
        prose = without_code(text)
        for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", prose):
            if not re.match(r"https?:", link) and "<" not in link and link != "link" and not (path.parent / link).exists():
                problems.append(f"{name}: dead link {link}")
        for path_text in re.findall(r"/home/kingrog/(?:\.claude|Documents/agent-workflow)/[\w./-]*\w", prose):
            if not Path(path_text).exists():
                problems.append(f"{name}: dead path {path_text}")
        references = re.findall(r"`coding` skill's \*\*([^*]+)\*\*", prose) + re.findall(r"\(`coding` skill, ([^)]+)\)", prose)
        problems += [f"{name}: the `coding` skill has no rule named {rule!r}" for rule in references if rule not in rules]
        if path.name != "SKILL.md":
            continue
        meta, body = frontmatter(text)
        skill = path.parent.name
        description = re.search(r"^description: *(.+)$", meta, re.M)
        if not description or f"name: {skill}\n" not in meta + "\n":
            problems.append(f"{name}: frontmatter needs a description and `name: {skill}`")
            continue
        words = len(description[1].split())
        automatic = "disable-model-invocation: true" not in meta
        skills[skill] = automatic
        always_loaded += words if automatic else 0
        if words > MAX_DESCRIPTION_WORDS:
            problems.append(f"{name}: description has {words} words, limit {MAX_DESCRIPTION_WORDS}")
        limit = OVER_LIMIT.get(skill, MAX_BODY_WORDS)
        if len(body.split()) > limit:
            problems.append(f"{name}: body has {len(body.split())} words, limit {limit}: move detail to a reference file")
    if len(agents.split()) > MAX_AGENTS_WORDS:
        problems.append(f"AGENTS.md has {len(agents.split())} words, limit {MAX_AGENTS_WORDS}: move rules to the skill they belong to")
    if always_loaded > MAX_ALWAYS_LOADED_WORDS:
        problems.append(f"always-loaded text has {always_loaded} words, limit {MAX_ALWAYS_LOADED_WORDS}")
    table = {name: bool(auto) for name, auto in re.findall(r"^\| `([\w-]+)`( \*auto\*)? \|", readme, re.M)}
    for skill in sorted(skills.keys() | table.keys()):
        if skills.get(skill) != table.get(skill):
            problems.append(f"README.md: the row for `{skill}` is missing, stale or has the wrong *auto* mark")
    return problems


if __name__ == "__main__":
    found = lint(ROOT)
    print("\n".join(found))
    sys.exit(bool(found))
