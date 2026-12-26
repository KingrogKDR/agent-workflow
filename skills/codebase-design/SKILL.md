---
name: codebase-design
description: "Deep-module design vocabulary: use when designing or deepening a module's interface, placing a seam, making code testable or AI-navigable, or another skill needs it."
---

Design **deep modules**. Use these terms exactly wherever code is designed or restructured: never "component", "service", "unit", "layer" or "wrapper" for module, "API" or "signature" for interface, "boundary" for seam.

## Glossary

- **Module**: anything with an interface and an implementation, at any scale: function, class, package, tier-spanning slice.
- **Interface**: everything a caller must know to use the module correctly: the type signature plus invariants, ordering, error modes, required configuration and performance. A module has exactly one.
- **Implementation**: the module's body of code.
- **Depth**: leverage at the interface: behaviour a caller or test can exercise per unit of interface learned. **Deep**: much behaviour behind a small interface. **Shallow**: interface nearly as complex as the implementation. Never a ratio of implementation lines to interface lines, which rewards padding.
- **Seam** (Feathers): a place where behaviour can be altered without editing in that place; where a module's interface lives.
- **Adapter**: a concrete thing satisfying an interface at a seam; it names a role, not substance.
- **Leverage**: what callers get from depth: one implementation pays back across N call sites and M tests.
- **Locality**: what maintainers get from depth: change, bugs, knowledge and verification concentrate in one place; fix once, fixed everywhere.

## Principles

- Shrink the interface: fewer methods, simpler parameters, more complexity hidden inside.
- Accept dependencies as parameters, and return results rather than producing side effects.
- Depth belongs to the interface. A deep module may be built from small swappable parts behind **internal seams** its own tests use; keep those out of the **external seam** at its interface.
- **Deletion test**: imagine deleting the module. Complexity that vanishes marks a pass-through; complexity that reappears across N callers marks a module earning its keep.
- **The interface is the test surface**: callers and tests cross the same seam. Wanting to test past it means the module is the wrong shape.
- **One adapter is a hypothetical seam; two make it real.** Add a port only when two adapters are justified (typically production and test); with one it is just indirection.
- Hold every module, seam, option and abstraction you propose to the `coding` skill's **Valid states only**.

## Going deeper

- Diagrams of deep and shallow modules, and code examples of testable interfaces: [SHAPES.md](SHAPES.md).
- Deepening a cluster given its dependencies (dependency categories, replacing tests): [DEEPENING.md](DEEPENING.md).
- Exploring alternative interfaces with parallel sub-agents: [DESIGN-IT-TWICE.md](DESIGN-IT-TWICE.md).
