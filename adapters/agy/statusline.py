#!/usr/bin/env python3
"""Antigravity CLI status line matching the default bar layout with token counts."""
import json
import re
import sys

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
MODEL_EFFORT_RE = re.compile(r"^(.*?)\s*\(([^)]+)\)\s*$")

RESET = "\033[0m"
DIM = "\033[38;5;244m"
SEP = f"{DIM} · {RESET}"
ORANGE = "\033[38;5;208m"
GREEN = "\033[38;5;113m"
YELLOW = "\033[38;5;220m"
RED = "\033[38;5;203m"


def fmt_tokens(n):
    try:
        n = float(n or 0)
    except (TypeError, ValueError):
        return "0"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return f"{int(n)}"


def fmt_reset(seconds):
    try:
        s = int(seconds)
    except (TypeError, ValueError):
        return ""
    if s <= 0:
        return ""
    if s >= 86400:
        return f"{s // 86400}d"
    if s >= 3600:
        return f"{s // 3600}h"
    return f"{max(1, s // 60)}m"


def parse_model_and_effort(data):
    model_obj = data.get("model") or {}
    if isinstance(model_obj, str):
        display = model_obj
    else:
        display = model_obj.get("display_name") or model_obj.get("id") or ""
    effort = (
        (model_obj.get("effort") if isinstance(model_obj, dict) else "")
        or data.get("effort")
        or data.get("reasoning_effort")
        or ""
    )
    match = MODEL_EFFORT_RE.match(display)
    if match:
        display = match.group(1).strip()
        if not effort:
            effort = match.group(2).strip()
    return display, str(effort).lower()


def extract_quota(data):
    quota = data.get("quota")
    if isinstance(quota, dict):
        # Prefer the 5h bucket for the active model family, else the lowest remaining bucket.
        candidates = []
        for key, val in quota.items():
            if isinstance(val, dict) and val.get("remaining_fraction") is not None:
                candidates.append((key, val["remaining_fraction"], val.get("reset_in_seconds")))
        if candidates:
            model_name = parse_model_and_effort(data)[0].lower()
            if "gemini" in model_name:
                preferred = [c for c in candidates if "gemini" in c[0].lower() and "5h" in c[0].lower()]
            else:
                preferred = [c for c in candidates if "5h" in c[0].lower()]
            pool = preferred or candidates
            _, frac, reset_s = min(pool, key=lambda c: c[1])
            return frac, fmt_reset(reset_s)
    ui = data.get("usageIndicators")
    if isinstance(ui, dict) and ui.get("quota_remaining_fraction") is not None:
        reset_s = ui.get("reset_in_seconds")
        reset_str = fmt_reset(reset_s) if reset_s is not None else str(ui.get("reset_time") or "")
        return ui["quota_remaining_fraction"], reset_str
    return None, ""


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}

    cw = data.get("context_window") or {}
    in_tok = cw.get("total_input_tokens") or 0
    out_tok = cw.get("total_output_tokens") or 0
    cu = cw.get("current_usage") or {}
    cur_tok = 0
    if isinstance(cu, dict):
        cur_tok = (
            (cu.get("input_tokens") or cu.get("input") or 0)
            + (cu.get("cache_creation_input_tokens") or 0)
            + (cu.get("cache_read_input_tokens") or 0)
        )

    left = f"{DIM}? for shortcuts{RESET}"

    right_parts = []
    if cur_tok > 0:
        right_parts.append(f"{DIM}ctx {fmt_tokens(cur_tok)}{RESET}")
    right_parts.append(f"{DIM}in {fmt_tokens(in_tok)} · out {fmt_tokens(out_tok)}{RESET}")

    state = data.get("agent_state") or ""
    if state:
        right_parts.append(f"{ORANGE}{state}{RESET}")

    model_name, effort = parse_model_and_effort(data)
    if model_name:
        right_parts.append(f"{DIM}{model_name}{RESET}")
    if effort:
        right_parts.append(f"{DIM}{effort}{RESET}")

    frac, reset_str = extract_quota(data)
    if frac is not None:
        pct = round(float(frac) * 100)
        color = GREEN if pct >= 50 else YELLOW if pct >= 20 else RED
        label = f"{pct}%({reset_str})" if reset_str else f"{pct}%"
        right_parts.append(f"{color}█ {label}{RESET}")

    right = SEP.join(right_parts)

    width = data.get("terminal_width") or 0
    vis_left = len(ANSI_RE.sub("", left))
    vis_right = len(ANSI_RE.sub("", right))
    gap = width - vis_left - vis_right - 2 if width else 4
    if gap < 2:
        gap = 2
    sys.stdout.write(f"{left}{' ' * gap}{right}")


if __name__ == "__main__":
    main()
