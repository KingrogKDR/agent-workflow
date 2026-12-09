# Smell baseline

A fixed set of Fowler code smells (_Refactoring_, ch.3) the Standards axis carries even when the repo documents nothing.

- **The repo overrides**: where a documented repo standard endorses what a smell would flag, suppress the smell.
- **Always a judgement call**: label each a heuristic ("possible Feature Envy"), never a hard violation.

Each reads _what it is_ → _how to fix_; match it against the diff:

- **Mysterious Name**: a function, variable or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design is murky.
- **Duplicated Code**: the same logic shape in more than one hunk or file of the change. → extract the shared shape, call it from both.
- **Feature Envy**: a method reaching into another object's data more than its own. → move it onto the data it envies.
- **Data Clumps**: the same few fields or params travelling together. → bundle them into one type, pass that.
- **Primitive Obsession**: a primitive or string standing in for a domain concept. → give the concept its own small type.
- **Repeated Switches**: the same `switch`/`if`-cascade on the same type recurring across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery**: one logical change forcing scattered edits across many files. → gather what changes together into one module.
- **Divergent Change**: one file or module edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality**: abstraction, parameters or hooks for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains**: long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man**: a class or function that mostly delegates onward. → cut it, call the real target directly.
- **Refused Bequest**: a subclass or implementer ignoring or overriding most of what it inherits. → drop the inheritance, use composition.

## Numeric triggers

Thresholds from ESLint/oxlint's complexity rules; the repo's linter config overrides them. Each is a judgement call like the smells above:

- **Deep Nesting**: blocks nested more than 3 levels. → guard clauses, or extract a deep function.
- **Long Parameter List**: more than 4 parameters. → look for a Data Clump.
- **Branchy Function**: cyclomatic complexity above 10. → a lookup table, polymorphism, or one function per case.
- **Large File**: over 500 lines _and_ mixing concerns; test, data and generated files are exempt. → split by concern (see Divergent Change).
