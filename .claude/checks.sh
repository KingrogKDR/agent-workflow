#!/usr/bin/env bash
# This repo's checks, called by hooks/checks.py as `checks.sh file <path>` or `checks.sh stop`, or by hand as `checks.sh stop`.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ $1 == file ]]; then
	case $2 in
	*.py) python3 -m py_compile "$2" ;;
	*.json) python3 -m json.tool "$2" >/dev/null ;;
	esac
	exit
fi

python3 scripts/lint_prose.py
for test in hooks/test_*.py adapters/*/test_*.py scripts/test_*.py evals/test_*.py; do
	python3 "$test" 2>&1 | tail -40
done
cd adapters/opencode/plugin
[[ -d node_modules ]] || bun install --frozen-lockfile --silent
bun test 2>&1
bunx tsc --noEmit
