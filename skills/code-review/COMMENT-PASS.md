# Comment and suppression pass

Run an extra read-only sub-agent over the diff:

- Only keep: legal/license headers, public contract doc comments, issue/RFC links for constraints code cannot express, and verified external/dependency gotchas.
- Flag every correctness/safety suppression or workaround comment in our own code as **`MUST KILL`** (naming the symbol to rename, type, or reshape instead of commenting).
- Quote any unverifiable external claim verbatim under **`REVIEW`** with the rule it claims.
