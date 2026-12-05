---
name: codebase-design
description: "Deep-module design vocabulary: use when designing or deepening a module's interface, placing a seam, making code testable or AI-navigable, or another skill needs it."
---

Design **deep modules**. Use these terms exactly wherever code is designed or restructured: never "component", "service", "unit", "layer" or "wrapper" for module, "API" or "signature" for interface, "boundary" for seam.

## Glossary

- **Module**: anything with an interface and an implementation, at any scale: function, class, package, tier-spanning slice.
- **Interface**: everything a caller must know to use the module correctly: the type signature plus invariants, ordering, error modes, required configuration and performance. A module has exactly one. Wider than a TypeScript `interface` or a class's public methods.
- **Implementation**: the module's body of code. Distinct from adapter: a Postgres repo is a small adapter with a large implementation, an in-memory fake the reverse. Say "adapter" when the seam is the topic, "implementation" otherwise.
- **Depth**: leverage at the interface: behaviour a caller or test can exercise per unit of interface learned. **Deep**: much behaviour behind a small interface. **Shallow**: interface nearly as complex as the implementation. Never a ratio of implementation lines to interface lines, which rewards padding.
- **Seam** (Feathers): a place where behaviour can be altered without editing in that place; where a module's interface lives. Its placement is a design decision separate from what goes behind it. "Boundary" is taken by DDD's bounded context.
- **Adapter**: a concrete thing satisfying an interface at a seam; it names a role, not substance.
- **Leverage**: what callers get from depth: one implementation pays back across N call sites and M tests.
- **Locality**: what maintainers get from depth: change, bugs, knowledge and verification concentrate in one place; fix once, fixed everywhere.

## Deep vs shallow

**Deep module** = small interface + lots of implementation:

```
┌─────────────────────┐
│   Small Interface   │  ← Few methods, simple params
├─────────────────────┤
│                     │
│  Deep Implementation│  ← Complex logic hidden
│                     │
└─────────────────────┘
```

**Shallow module** = large interface + little implementation (avoid):

```
┌─────────────────────────────────┐
│       Large Interface           │  ← Many methods, complex params
├─────────────────────────────────┤
│  Thin Implementation            │  ← Just passes through
└─────────────────────────────────┘
```

## Principles

- Shrink the interface: fewer methods, simpler parameters, more complexity hidden inside. Fewer methods mean fewer tests; fewer parameters, simpler test setup.
- Accept dependencies as parameters:

  ```typescript
  // Testable
  function processOrder(order, paymentGateway) {}

  // Hard to test
  function processOrder(order) {
    const gateway = new StripeGateway();
  }
  ```

- Return results rather than producing side effects:

  ```typescript
  // Testable
  function calculateDiscount(cart): Discount {}

  // Hard to test
  function applyDiscount(cart): void {
    cart.total -= discount;
  }
  ```
- Depth belongs to the interface. A deep module may be built from small swappable parts behind **internal seams** its own tests use; keep those out of the **external seam** at its interface.
- **Deletion test**: imagine deleting the module. Complexity that vanishes marks a pass-through; complexity that reappears across N callers marks a module earning its keep.
- **The interface is the test surface**: callers and tests cross the same seam. Wanting to test past it means the module is the wrong shape.
- **One adapter is a hypothetical seam; two make it real.** Add a port only when two adapters are justified (typically production and test); with one it is just indirection.
- Hold every module, seam, option and abstraction you propose to `CLAUDE.md`'s **Valid states only**.

## Going deeper

- Deepening a cluster given its dependencies (dependency categories, replacing tests): [DEEPENING.md](DEEPENING.md).
- Exploring alternative interfaces with parallel sub-agents: [DESIGN-IT-TWICE.md](DESIGN-IT-TWICE.md).
