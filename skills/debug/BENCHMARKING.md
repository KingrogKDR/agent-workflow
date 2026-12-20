# Benchmarking

Vet any performance number (baseline, before/after PR, optimization harness, or library/config choice) with evidence from runs, not guesses from reading code.

For a quick ballpark, one run is enough: still check questions 4 and 7 and state it is one run. A choice between options is never a ballpark.

## Before running

- Write down the exact claim to test (e.g. "export is 30% faster at p50 on 60k rows").
- Read the measurement script: note what it times, counts, and ignores.
- Check host load (`uptime`) and cores (`nproc`). If the machine is busy and cannot be quieted, interleave runs so both sides see the same noise, and state that in the report.

## The 7 questions

1. **Why not double?** Name the limiter from an unreported profiling run (`perf`, `py-spy`, `node --cpu-prof`, `go test -bench` + `pprof`, `pidstat`, `strace -c`). Check whether the load generator saturated first.
2. **Was it tuned?** Run every side as production runs it (release builds, prod flags/env, batching/transactions, pools, matching cache warmth, same versions/data). If a setting is the limiter (debug build, per-row commit, missing index), tune and re-measure before picking a winner.
3. **Did it break limits?** Check the arithmetic against disk/network bandwidth, CPU cores, and Amdahl's law (removing a 10% share yields at most ~11% speedup). Beating a physical limit means you measured a cache, no-op, or bug.
4. **Did it error?** Count failures and non-success responses and verify outputs are correct, not just present. Rejections are often fast.
5. **Does it reproduce?** Run each side ≥5 times, alternating (A, B, A, B…). Report median and range. A gap smaller than run-to-run variation is no measurable difference.
6. **Does it matter?** Pair any microbenchmark with the end-to-end path a user waits on, at realistic data size and concurrency, showing the micro share of the whole.
7. **Did it even happen?** Confirm the work actually executed inside the timed region (server received requests, rows written, bytes read, result consumed — beware lazy generators, unawaited promises, JIT dead-code elimination, timeouts).

## Report

- Lead with the verdict: **faster**, **slower**, **no measurable difference**, or **inconclusive**.
- Give the number + unit, run count, median + range, and the limiter.
- Call the verdict **inconclusive** when claiming a difference without naming the limiter, when a side ran untuned, or when questions 4 or 7 were unchecked; name the gap.
