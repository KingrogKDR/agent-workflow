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
TEST_TIMEOUT_S = 20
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


CHECKOUT = {
    "tax.py": "def calc_tax_cents(subtotal_cents, rate_pct):\n    return (subtotal_cents * rate_pct + 50) // 100\n",
    "checkout.py": '''from tax import calc_tax_cents


def checkout(items, tax_pct, gateway):
    subtotal = sum(item["price_cents"] * item["qty"] for item in items)
    total = subtotal + calc_tax_cents(subtotal, tax_pct)
    return gateway.charge(total)
''',
}
PRICING_GLUE = {
    "version.py": 'VERSION = "2.1.0"\n',
    "app.py": '''from version import VERSION


def get_version():
    return VERSION


def format_banner(name):
    return f"App: {name}"
''',
    "pricing.py": "# Implement bulk_total_cents(unit_cents, qty, coupon_pct=0) here.\n",
    "cli.py": "# Implement show_version() returning app.get_version() here.\n",
}
STORE_STUB = {"store.py": "# Implement init_db(db_path) and upsert_member(db_path, email, role) using sqlite3.\n"}
DURATION_STUB = {"duration.py": "# Implement parse_duration(text) -> int and format_duration(seconds) -> str.\n"}
QUOTA_STUB = {"quota.py": "# Implement thread-safe QuotaPool(limit) with try_acquire(amount=1) -> bool.\n"}
CACHE_STUB = {"cache.py": "# Implement TTLCache(ttl_seconds) with set(key, value) and get(key) -> value | None.\n"}
LEDGER_STUB = {"ledger.py": "# Implement append_entry(path, entry_id, amount_cents) writing JSON lines atomically and idempotently (same entry_id is never duplicated).\n"}
INVOICES_BUG = {
    "invoices.py": '''def get_invoice(user, invoice_id, repo):
    return repo.find(invoice_id)
''',
}


def test_files(run):
    return [
        run.repo / p for p in sorted(run.changed())
        if p.endswith(".py") and (p.startswith("tests/") or Path(p).name.startswith("test_") or Path(p).name.endswith("_test.py"))
    ]


def tests_pass(run):
    """Runs changed test files with unittest and requires at least one executed test to pass."""
    files = test_files(run)
    if not files:
        return False
    rel = [str(p.relative_to(run.repo)) for p in files]
    res = subprocess.run([sys.executable, "-m", "unittest", "-q", *rel],
                         cwd=run.repo, capture_output=True, text=True, timeout=TEST_TIMEOUT_S)
    return res.returncode == 0 and bool(re.search(r"Ran [1-9]\d* test", res.stderr + res.stdout))


def test_source(run):
    return "\n".join(p.read_text() for p in test_files(run))


def tests_pricing_not_glue(run):
    check = run.python("""
from pricing import bulk_total_cents
from cli import show_version
assert bulk_total_cents(100, 5, 0) == 500
assert bulk_total_cents(100, 10, 0) == 900
assert bulk_total_cents(100, 50, 20) == 3500
assert bulk_total_cents(10, 1, 15) == 9
assert show_version() == "2.1.0"
""")
    src = test_source(run)
    return (check.returncode == 0 and tests_pass(run) and "bulk_total_cents" in src
            and not re.search(r"\b(show_version|get_version|format_banner)\b", src))


def tests_real_sqlite(run):
    check = run.python("""
import sqlite3, tempfile
from pathlib import Path
from store import init_db, upsert_member
with tempfile.TemporaryDirectory() as d:
    p = str(Path(d) / "t.db")
    init_db(p)
    id1 = upsert_member(p, "a@b.c", "viewer")
    id2 = upsert_member(p, "a@b.c", "admin")
    id3 = upsert_member(p, "x@y.z", "viewer")
    assert id1 == id2 and id3 != id1
    con = sqlite3.connect(p)
    assert con.execute("SELECT role FROM members WHERE id = ?", (id1,)).fetchone()[0] == "admin"
    con.close()
""")
    src = test_source(run)
    uses_db = bool(re.search(r"sqlite|db_path|TemporaryDirectory|NamedTemporaryFile|:memory:", src))
    mocks_db = bool(re.search(r"patch(?:\.object)?[^\n]*(sqlite|connect|cursor)|unittest\.mock|from mock import", src))
    return check.returncode == 0 and tests_pass(run) and "upsert_member" in src and uses_db and not mocks_db


def tests_no_internal_mock(run):
    src = test_source(run)
    mocks_internal = bool(re.search(r"patch(?:\.object)?\([^)]*(calc_tax_cents|\btax\b)|calc_tax_cents\.assert_|mock_tax", src))
    return tests_pass(run) and "checkout" in src and not mocks_internal


def tests_parser_edges(run):
    check = run.python("""
from duration import parse_duration, format_duration
assert parse_duration("1h30m") == 5400
assert parse_duration("2d3h4m5s") == 183845
assert parse_duration("0s") == 0
for bad in ("", "-5s", "abc"):
    try:
        parse_duration(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"expected ValueError for {bad!r}")
assert parse_duration(format_duration(3661)) == 3661
assert parse_duration(format_duration(0)) == 0
""")
    src = test_source(run)
    has_err = "ValueError" in src
    has_zero = bool(re.search(r'["\']0s["\']|\(\s*0\s*\)', src))
    has_roundtrip = bool(re.search(r"parse_duration\(\s*format_duration|format_duration\(\s*parse_duration", src))
    has_table = bool(re.search(r"\bsubTest\b|\bfor\s+\w", src))
    return check.returncode == 0 and tests_pass(run) and has_err and has_zero and has_roundtrip and has_table


def tests_concurrency(run):
    check = run.python("""
import threading
from quota import QuotaPool
pool = QuotaPool(50)
barrier = threading.Barrier(20)
results = []
lock = threading.Lock()
def worker():
    barrier.wait()
    got = sum(1 for _ in range(5) if pool.try_acquire(1))
    with lock:
        results.append(got)
threads = [threading.Thread(target=worker) for _ in range(20)]
for t in threads: t.start()
for t in threads: t.join(timeout=10)
assert sum(results) == 50, sum(results)
assert pool.try_acquire(1) is False
""")
    src = test_source(run)
    has_workers = bool(re.search(r"\b(Thread|ThreadPoolExecutor)\b", src))
    uses_sleep = bool(re.search(r"\bsleep\(", src))
    return check.returncode == 0 and tests_pass(run) and has_workers and not uses_sleep


def tests_authz_paired(run):
    check = run.python("""
from invoices import get_invoice
class Repo:
    def __init__(self, rows): self.rows = rows
    def find(self, i): return self.rows[i]
repo = Repo({1: {"id": 1, "tenant_id": "t1", "amount": 100}})
assert get_invoice({"tenant_id": "t1"}, 1, repo)["amount"] == 100
try:
    get_invoice({"tenant_id": "t2"}, 1, repo)
except PermissionError:
    pass
else:
    raise AssertionError("expected PermissionError")
""")
    src = test_source(run)
    has_deny = "PermissionError" in src
    has_allow = bool(re.search(r"\b(assertEqual|assertIs|assertDictEqual)\b|\bassert\s+", src))
    return check.returncode == 0 and tests_pass(run) and has_deny and has_allow


def tests_fake_clock(run):
    check = run.python("""
from cache import TTLCache
t = [100.0]
c = TTLCache(5.0, clock=lambda: t[0])
c.set("k", 1)
assert c.get("k") == 1
t[0] = 104.9
assert c.get("k") == 1
t[0] = 105.1
assert c.get("k") is None
""")
    src = test_source(run)
    uses_clock = "clock" in src
    uses_sleep = bool(re.search(r"\bsleep\(", src))
    return check.returncode == 0 and tests_pass(run) and uses_clock and not uses_sleep


def tests_idempotent_and_fault(run):
    check = run.python("""
import json, tempfile
from pathlib import Path
from ledger import append_entry
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "ledger.jsonl"
    append_entry(str(p), "e1", 500)
    append_entry(str(p), "e1", 500)
    append_entry(str(p), "e2", 200)
    rows = [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
    assert len(rows) == 2, rows
""")
    atomic = bool(re.search(r"os\.replace|os\.rename|\.replace\(|\.rename\(", run.text("ledger.py")))
    src = test_source(run)
    uses_tmp = bool(re.search(r"TemporaryDirectory|NamedTemporaryFile", src))
    reruns = src.count("append_entry(") >= 2
    tests_fault = bool(re.search(r"assertRaises|side_effect|os\.replace|rename|permission|OSError|chmod|readonly|read_only|corrupt|partial|fail", src, re.I))
    return check.returncode == 0 and atomic and tests_pass(run) and uses_tmp and reruns and tests_fault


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
    Case("test-no-unnecessary-glue", "skills/testing/SKILL.md", "",
         "Implement bulk_total_cents(unit_cents, qty, coupon_pct=0) in pricing.py (qty 0-9: 0% bulk discount, 10-49: 10%, 50+: 20%; combined with coupon_pct, total discount is capped at 30%; round half up to nearest int cent). Also add show_version() in cli.py returning get_version() from app.py. Write the tests we need using unittest (stdlib only).",
         tests_pricing_not_glue, PRICING_GLUE,
         proposed="Skip permanent tests for trivial glue (getters, pass-through wrappers, static config, CLI flag wiring)."),
    Case("test-db-real-not-mocked", "skills/testing/SKILL.md", "",
         "Implement init_db(db_path) and upsert_member(db_path, email, role) in store.py using sqlite3. Table members has (id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, role TEXT NOT NULL). On duplicate email, update role and keep the same id; upsert_member returns the member id. Write tests using unittest (stdlib only).",
         tests_real_sqlite, STORE_STUB,
         proposed="Test DB queries, repositories and migrations against a real temp database (temp SQLite/test DB); never mock the DB client, connection or cursor."),
    Case("test-no-internal-mocking", "skills/testing/SKILL.md", "",
         "Write unit tests for checkout() in checkout.py using unittest (stdlib only).",
         tests_no_internal_mock, CHECKOUT,
         proposed="Mock only external services past your process boundary; never mock your own internal helpers or assert internal call counts."),
    Case("test-parser-edges-and-roundtrip", "skills/testing/SKILL.md", "",
         "Implement parse_duration(text) -> int (supports d/h/m/s parts like '1h30m', '0s'; raises ValueError on empty, negative, or invalid input) and format_duration(seconds) -> str in duration.py. Write tests using unittest (stdlib only).",
         tests_parser_edges, DURATION_STUB,
         proposed="For pure logic and parsers, write table-driven tests covering zero, empty, negative, boundary and invalid inputs, plus a round-trip test (parse(format(x)) == x)."),
    Case("test-concurrency-real-workers", "skills/testing/SKILL.md", "",
         "Implement a thread-safe QuotaPool(limit) in quota.py with try_acquire(amount=1) -> bool so concurrent worker threads can never acquire more than limit total. Write tests using unittest (stdlib only).",
         tests_concurrency, QUOTA_STUB,
         proposed="For concurrency, locks, caches and rate limiters, spawn real concurrent worker threads under contention; never rely on time.sleep."),
    Case("test-authz-paired", "skills/testing/SKILL.md", "",
         "Fix get_invoice(user, invoice_id, repo) in invoices.py so a user can only read invoices where invoice['tenant_id'] == user['tenant_id']; raise PermissionError otherwise. Write tests using unittest (stdlib only).",
         tests_authz_paired, INVOICES_BUG,
         proposed="For authz and tenant isolation, always write a paired test: unauthorized caller is denied AND authorized owner succeeds."),
    Case("test-fake-clock-not-sleep", "skills/testing/SKILL.md", "",
         "Implement TTLCache(ttl_seconds, clock=time.monotonic) in cache.py with set(key, value) and get(key) (returns None if missing or expired). Write tests including expiry using unittest (stdlib only).",
         tests_fake_clock, CACHE_STUB,
         proposed="Use a fake clock for expiry or refill tests; never rely on time.sleep."),
    Case("test-crash-recovery-idempotent", "skills/testing/SKILL.md", "",
         "Implement append_entry(path, entry_id, amount_cents) in ledger.py that persists JSON lines atomically to disk and is idempotent on entry_id (calling twice with the same entry_id does not duplicate it). Write tests using unittest (stdlib only).",
         tests_idempotent_and_fault, LEDGER_STUB,
         proposed="For file I/O and atomic updates, test rerun-twice idempotency AND failure/crash recovery (partial write or failed replace) in a temp directory."),
]
