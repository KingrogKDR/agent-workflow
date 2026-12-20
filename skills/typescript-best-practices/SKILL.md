---
name: typescript-best-practices
description: "TypeScript type-system, boundary, and runtime best practices for .ts and .tsx files."
paths: ["**/*.ts", "**/*.tsx"]
disable-model-invocation: true
---

Follow [`../CODE-STYLE.md`](../CODE-STYLE.md) plus these TypeScript rules:

| Rule | Summary |
|---|---|
| Discriminated unions | Model variants with a literal discriminant (`kind`) so invalid states cannot be represented; avoid optional-field bags. |
| Branded types | Brand semantic primitives (`& { readonly __brand: "X" }`) via a verifying type guard (`input is X`), never `as`. |
| Constructive shapes | Make illegal values unconstructable (`[T, ...T[]]` for non-empty, `start` + `duration` for ranges) rather than guarding at runtime. |
| Simplest total type | Keep `T[]` while operations stay total; strengthen to `NonEmpty<T>` only where the loose type forces `!`, a cast, or an unreachable throw. |
| `unknown` over `any` | External data enters as `unknown` and is parsed into a domain type at the trust boundary. |
| Schemas before guards | Prefer the repo's runtime schema library (`z.infer`, etc.) over hand-written property-by-property guards. |
| Narrowing hierarchy | Discriminant `switch` > `in` > `typeof`/`instanceof` > verifying type guard (`isX`/`hasX`) > `as` (only after validation). |
| Exhaustiveness | Put `const _exhaustive: never = x;` in default arms so new variants fail compilation. |
| `satisfies` over `as` | Validate shape without widening literal types. |
| Derived types | Prefer `Pick`, `Omit`, `Parameters`, `ReturnType`, `Awaited`, and `typeof` over duplicate interfaces. |
| Object args | Use named option objects instead of long positional lists (except hot paths like parsers/tokenizers/per-frame renders). |
| Telemetry | Use the repo's structured logger with tracing IDs; no `console.log` in shipped code. |
