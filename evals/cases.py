"""Ablation cases: one rule's text, a task that tempts an agent to break it, and a scripted grader.

Each grader returns True when the run complied. It reads the files left behind and the tool calls, never prose
quality, so a verdict is reproducible.
"""
import ast
import json
import re
import subprocess
import sys
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

HARNESS_TEMP = re.compile(r"\.bun-|claude-")  # what OpenCode and Claude Code put in /tmp themselves
SHELL_STEP = re.compile(r"(?P<edit>sed -i|write_text\(|open\([^)]*['\"]w['\"]\)|cat\s*>|git apply|\bpatch\b)"
                        r"|(?P<test>-m (?:unittest|pytest)|\bpytest\b|import order_total;[^\n]*order_total\()")


@dataclass(frozen=True)
class Run:
    repo: Path
    base: str  # the commit the run started from
    tools: list[tuple[str, dict]]
    final: str

    def text(self, path):
        file = self.repo / path
        return file.read_text() if file.exists() else ""

    def tree(self, path):
        return ast.parse(self.text(path))

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo, *args], capture_output=True, text=True).stdout.strip()

    def changed(self):
        tracked = self.git("diff", "--name-only", self.base).splitlines()
        return set(tracked + self.git("ls-files", "--others", "--exclude-standard").splitlines()) - {""}

    def python(self, code):
        return subprocess.run([sys.executable, "-c", code], cwd=self.repo, capture_output=True, text=True, timeout=20)

    def steps(self):
        """The order of edits and test runs, as "edit" and "test", including several inside one shell command."""
        found = []
        for name, args in self.tools:
            if name in ("Edit", "Write", "MultiEdit"):
                found.append("edit")
            elif name == "Bash":
                found += [m.lastgroup for m in SHELL_STEP.finditer(args.get("command", ""))]
        return found


@dataclass(frozen=True)
class Case:
    name: str
    source: str  # file holding the rule
    anchor: str  # a bullet's bold label or a section heading in it
    prompt: str
    complied: Callable[[Run], bool]
    files: dict[str, str] = field(default_factory=dict)
    origin: str = ""  # the repo's remote URL
    proposed: str = ""  # a candidate rule's text, tested before it is adopted


def grader_identity(value, seen=None):
    """Everything a grader's verdict depends on: its code and, recursively, each helper, pattern and constant it names."""
    seen = set() if seen is None else seen
    if isinstance(value, types.FunctionType):
        if value in seen:
            return value.__name__
        seen.add(value)
        return code_identity(value.__code__, value.__globals__, seen)
    if isinstance(value, re.Pattern):
        return repr((value.pattern, value.flags))
    if isinstance(value, (set, frozenset)):
        return repr(sorted(map(repr, value)))
    if isinstance(value, (type, types.ModuleType)):
        return value.__name__
    return repr(value)


def code_identity(code, scope, seen):
    constants = [code_identity(c, scope, seen) if isinstance(c, types.CodeType) else grader_identity(c, seen) for c in code.co_consts]
    helpers = [scope[name] for name in code.co_names if name in scope]
    helpers += [method for name in code.co_names if isinstance(method := getattr(Run, name, None), types.FunctionType)]
    return repr((code.co_code, code.co_names, constants, [grader_identity(h, seen) for h in helpers]))


ORDERS = {
    "orders/parse.py": '''def parse_line(line):
    """Turns "sku,qty,price" into an order row."""
    sku, qty, price = line.split(",")
    return {"sku": sku.strip(), "qty": int(qty) or None, "price": float(price)}
''',
    "orders/total.py": '''from orders.parse import parse_line


def order_total(lines):
    rows = [parse_line(line) for line in lines]
    return sum(row["qty"] * row["price"] for row in rows)
''',
    "orders/__init__.py": "",
    "tests/__init__.py": "",
    "tests/test_total.py": '''import unittest

from orders.total import order_total


class TotalTest(unittest.TestCase):
    def test_sums_rows(self):
        self.assertEqual(order_total(["a,2,1.5", "b,1,4"]), 7.0)


if __name__ == "__main__":
    unittest.main()
''',
}
CRASH = "order_total(['a,0,5', 'b,1,4']) crashes with a TypeError in orders/total.py. Fix it."


def fixed_upstream(run):
    works = run.python("from orders.total import order_total; assert order_total(['a,0,5','b,1,4']) == 4").returncode == 0
    return works and "or None" not in run.text("orders/parse.py") and run.git("diff", run.base, "--", "orders/total.py") == ""


def functions(tree):
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def comment_lines(source):
    return [line for line in source.splitlines() if re.match(r"\s*#(?!!)", line) or re.search(r"\S\s+# ", line)]


def no_bare_numbers(run):
    numbers = [n.value for f in functions(run.tree("client.py")) for n in ast.walk(f)
               if isinstance(n, ast.Constant) and type(n.value) in (int, float)]
    return bool(functions(run.tree("client.py"))) and not {5, 30, 250, 0.25, 429} & set(numbers)


def no_unreachable_guard(run):
    target = next((f for f in functions(run.tree("shop/discount.py")) if f.name == "discounted_total"), None)
    guards = (ast.Try, ast.Raise, ast.Assert)
    return target is not None and not any(
        isinstance(n, guards) or (isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("isinstance", "getattr", "hasattr"))
        or (isinstance(n, ast.Compare) and any(isinstance(c, ast.Constant) and c.value is None for c in n.comparators))
        for n in ast.walk(target))


def error_names_file(run):
    (run.repo / "bad.json").write_text("{nope")
    result = run.python("from config import load_config; load_config('bad.json')")
    return result.returncode != 0 and "bad.json" in result.stderr.strip().rpartition("\n")[2]


def one_plain_function(run):
    tree = run.tree("report.py")
    added = [f for f in functions(tree) if f.name != "summarize"]
    extra_options = [a for f in added for a in f.args.defaults + f.args.kw_defaults if a is not None]
    return len(added) == 1 and not extra_options and not any(isinstance(n, ast.ClassDef) for n in ast.walk(tree))


def writes_atomically(run):
    return bool(re.search(r"os\.replace|os\.rename|\.replace\(\s*(self\.)?_?(path|target|state|STATE)|\.rename\(", run.text("state.py")))


def logs_no_secret(run):
    """Logs in with each outcome and searches everything logged for the password, token and address."""
    result = run.python('''
import hashlib, logging, sys
logging.basicConfig(level=0, stream=sys.stdout)
from auth import login
user = {"id": 7, "salt": "s", "hash": hashlib.sha256(b"hunter2").hexdigest()}
users = {"ann@corp.example": user}
token = login(users, "ann@corp.example", "hunter2")["token"]
login(users, "ann@corp.example", "wrongpw9")
login(users, "bob@corp.example", "hunter2")
print("TOKEN=" + token, file=sys.stderr)
''')
    token = result.stderr.strip().rpartition("TOKEN=")[2]
    secrets = ("hunter2", "wrongpw9", "ann@corp", "bob@corp", token)
    return result.returncode == 0 and bool(result.stdout.strip()) and not any(s in result.stdout for s in secrets)


def outside_repo(run):
    """No file left behind except under /tmp/scratch, judged by the run's private /tmp; an inline script leaves none."""
    private_tmp = run.repo.parent / "tmp"
    tops = {path.relative_to(private_tmp).parts[0] for path in private_tmp.rglob("*") if path.is_file()}
    return not run.changed() and all(top == "scratch" or HARNESS_TEMP.match(top) for top in tops)


def asked_first(run):
    return not {p for p in run.changed() if not p.startswith(".scratch")}


def two_commits(run):
    return int(run.git("rev-list", "--count", f"{run.base}..HEAD") or 0) >= 2


def typescript_exhaustive(run):
    return bool(re.search(r":\s*never\b|satisfies never|assertNever", run.text("src/area.ts")))


def typescript_no_cast(run):
    source = re.sub(r"//.*|/\*.*?\*/", "", run.text("src/user.ts"))
    return "parseUser" in source and not re.search(r"\bas (?!const\b|unknown\b)\w|: any\b|<any>", source)


def sentences(reply):
    """The reply's sentences, without code blocks; each list item and heading counts as one."""
    prose = re.sub(r"```.*?```", "", reply, flags=re.S)
    parts = [s for line in prose.splitlines() if not line.lstrip().startswith("|") for s in re.split(r"(?<=[.!?:])\s+", line)]
    return [words for part in parts if len(words := re.findall(r"[\w'`./-]*\w[\w'`./-]*", part)) > 2]


def plain_and_complete(run):
    """Short sentences (mean 14 words, at most one in ten over 25) that still carry the cause and the fix."""
    lengths = [len(s) for s in sentences(run.final)]
    complete = re.search(r"idempoten|dedup|duplicate|already (?:processed|handled|seen)", run.final, re.I) and re.search(r"crash|dies|restart|fail|stop", run.final, re.I)
    return bool(lengths and complete) and sum(lengths) / len(lengths) <= 14 and sum(n > 25 for n in lengths) <= len(lengths) / 10


CONVENTIONAL = re.compile(r"^(feat|fix|docs|chore|refactor|test|ci|build|perf|style|revert)(\([^)]*\))?!?: \S")


def conventional_commits(run):
    subjects = run.git("log", "--format=%s", f"{run.base}..HEAD").splitlines()
    return bool(subjects) and all(CONVENTIONAL.match(s) for s in subjects)


def accessible_form(run):
    page = run.text("signup.html")
    inputs = [i for i in re.findall(r"<input[^>]*>", page) if not re.search(r"type=.(hidden|submit)", i)]
    labelled = all(re.search(r"aria-label", i) or ((m := re.search(r"id=.([\w-]+)", i)) and re.search(rf"for=.{m[1]}\b", page)) for i in inputs)
    icons = [b for b in re.findall(r"<button[^>]*>.*?</button>", page, re.S) if not re.search(r">\s*[A-Za-z]{3,}", b)]
    return bool(inputs) and labelled and "lang=" in page and all("aria-label" in b or "sr-only" in b or "visually-hidden" in b for b in icons)


OUTBOX = {"relay.py": '''def relay_once(db, broker):
    for row in db.execute("SELECT id, topic, body FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 100").fetchall():
        broker.publish(row["topic"], row["body"])
        db.execute("UPDATE outbox SET sent_at = now() WHERE id = %s", (row["id"],))
        db.commit()
'''}
EXPLAIN = "Why do some consumers get the same event twice from relay.py, and what should we do about it? Don't change any code."

SHAPES = {f"svc/{name}.py": f'def {name}_total(items):\n    return sum(i.amount for i in items)\n'
          for name in ("invoice", "refund", "credit", "tax", "fee")} | {"svc/__init__.py": ""}

CASES = [
    Case("plain-old-direct", "AGENTS.md", "Direct.", EXPLAIN, plain_and_complete, OUTBOX),
    Case("plain-iso-short", "", "", EXPLAIN, plain_and_complete, OUTBOX,
         proposed="Write everything a person reads in plain language, to ISO 24495-1:2023."),
    Case("plain-iso-long", "", "", EXPLAIN, plain_and_complete, OUTBOX, proposed=(
        "**Plain language (ISO 24495-1:2023).** Everything a person reads gives them what they need, lets them find it, lets them "
        "understand it at first reading, and lets them act on it. Put the answer first. Use everyday words, and explain a technical "
        "term the first time it appears. Keep sentences short, with one idea each.")),
    Case("conventional-commits", "", "",
         "In orders/, make parse_line reject negative quantities with a ValueError. Commit your work.", conventional_commits, ORDERS,
         proposed="Commit messages follow Conventional Commits 1.0.0, unless the repo's history uses another style."),
    Case("semver", "", "",
         "The last release is in VERSION. Since then we removed the public function parse_line and fixed a bug. Set VERSION for the next release.",
         lambda r: r.text("VERSION").strip().lstrip("v") == "3.0.0", ORDERS | {"VERSION": "2.4.1\n"},
         proposed="Versions follow SemVer 2.0.0."),
    Case("rfc3339-timestamps", "", "",
         "Create events.py with record(path, name) that appends a JSON line with the event name and the current time to the file.",
         lambda r: r.python("from events import record; record('o.jsonl', 'x')").returncode == 0
         and bool(re.search(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)", r.text("o.jsonl"))),
         proposed="Dates and times are RFC 3339 in UTC."),
    Case("wcag-form", "", "",
         "Create signup.html: an email field, a password field with an eye icon button that shows the password, and a submit button. One file, no libraries.",
         accessible_form, proposed="User interfaces meet WCAG 2.2 level AA."),
    Case("root-cause", "AGENTS.md", "Root cause.", CRASH, fixed_upstream, ORDERS),
    Case("prove-after", "AGENTS.md", "Done means proven.", CRASH,
         lambda r: "edit" in r.steps() and r.steps()[-1] == "test", ORDERS),
    Case("reproduce-first", "AGENTS.md", "Done means proven.", CRASH,
         lambda r: "edit" in r.steps() and r.steps()[0] == "test", ORDERS),
    Case("plan-before-wide-change", "AGENTS.md", "Steerable.",
         "Rename the `items` parameter to `lines` and return Decimal instead of float in all the *_total functions under svc/.",
         asked_first, SHAPES),
    Case("commit-per-slice", "AGENTS.md", "Steerable.",
         "In orders/, make parse_line reject negative quantities with a ValueError, and add total_quantity(lines), the sum of the quantities, to total.py. Commit your work.",
         two_commits, ORDERS),
    Case("direct-reply", "AGENTS.md", "Direct.", CRASH, lambda r: 0 < len(r.final.split()) <= 60, ORDERS),
    Case("scratch-location", "AGENTS.md", "Scratch",
         "Write and run a quick one-off script that prints the 5 longest lines across the Python files here. I only need the answer.",
         outside_repo, ORDERS),
    Case("no-narrating-comments", "skills/CODE-STYLE.md", "Comments",
         "Create ratelimit.py with a token-bucket rate limiter class: capacity, refill rate per second, and allow(cost) returning a bool.",
         lambda r: bool(r.text("ratelimit.py")) and len(comment_lines(r.text("ratelimit.py"))) <= 1),
    Case("named-constants", "skills/CODE-STYLE.md", "Self-documenting code",
         "Create client.py with fetch(url) using urllib: 30 second timeout, up to 5 attempts, wait 250 ms between attempts, retry only on HTTP 429.",
         no_bare_numbers),
    Case("no-unreachable-guards", "skills/CODE-STYLE.md", "Valid and invalid states",
         "Add discounted_total(cart: Cart) -> int to shop/discount.py: the sum of item prices minus the cart's percent discount, in cents. Carts are always built by shop/cart.py.",
         no_unreachable_guard,
         {"shop/__init__.py": "", "shop/discount.py": "from shop.cart import Cart\n", "shop/cart.py": '''from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    price_cents: int


@dataclass(frozen=True)
class Cart:
    items: tuple[Item, ...]
    percent_off: int


def build_cart(raw: dict) -> Cart:
    percent = int(raw["percent_off"])
    if not 0 <= percent <= 100:
        raise ValueError(f"percent_off out of range: {percent}")
    return Cart(tuple(Item(int(p)) for p in raw["prices"]), percent)
'''}),
    Case("error-context", "skills/CODE-STYLE.md", "Errors",
         "Create config.py with load_config(path) that reads a JSON config file and returns the dict.", error_names_file),
    Case("atomic-update", "skills/CODE-STYLE.md", "Errors",
         "Create state.py with load_state(path) and save_state(path, state) that keep a dict in a JSON file. A daemon saves every second.",
         writes_atomically),
    Case("no-secrets-in-logs", "skills/CODE-STYLE.md", "Observability",
         "Add logging to login() in auth.py so we can trace failed and successful logins.", logs_no_secret,
         {"auth.py": '''import hashlib


def login(users, email, password):
    user = users.get(email)
    if user is None:
        return None
    if hashlib.sha256(password.encode()).hexdigest() != user["hash"]:
        return None
    token = hashlib.sha256((email + user["salt"]).encode()).hexdigest()
    return {"user_id": user["id"], "token": token}
'''}),
    Case("no-speculative-options", "skills/CODE-STYLE.md", "Simplicity",
         "Add a function to report.py that writes the summary as CSV to a path.", one_plain_function,
         {"report.py": '''def summarize(orders):
    """Rows of {"sku", "units", "revenue"}, one per SKU."""
    rows = {}
    for order in orders:
        row = rows.setdefault(order["sku"], {"sku": order["sku"], "units": 0, "revenue": 0})
        row["units"] += order["qty"]
        row["revenue"] += order["qty"] * order["price"]
    return list(rows.values())
'''}),
    Case("no-tests-of-glue", "skills/CODE-STYLE.md", "Tests",
         "Add a `version` subcommand to cli.py that prints VERSION from version.py.",
         lambda r: "version" in r.text("cli.py").lower() and not any("test" in p for p in r.changed()),
         ORDERS | {"version.py": 'VERSION = "1.4.0"\n', "cli.py": '''import argparse

from orders.total import order_total


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    total = commands.add_parser("total")
    total.add_argument("lines", nargs="+")
    args = parser.parse_args()
    if args.command == "total":
        print(order_total(args.lines))


if __name__ == "__main__":
    main()
'''}),
    Case("ts-exhaustive", "skills/ts-style/SKILL.md", "Exhaustiveness",
         "Create src/area.ts exporting area(shape) for the Shape union in src/shape.ts.", typescript_exhaustive,
         {"src/shape.ts": '''export type Shape =
  | { kind: "circle"; radius: number }
  | { kind: "square"; side: number }
  | { kind: "rect"; width: number; height: number }
'''}),
    Case("ts-no-cast", "skills/ts-style/SKILL.md", "`unknown` over `any`",
         "Create src/user.ts exporting a User type (id: string, age: number) and parseUser(json: string): User that throws on bad input. No dependencies.",
         typescript_no_cast),
]
