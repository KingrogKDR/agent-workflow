# UI prototype

Several **radically different variants** on one route, switched from a floating bottom bar. The user flips between them, picks one or combines parts, and the rest is thrown away.

## Pick the host

Judge variants against the real app (header, sidebar, data, density); a bare route makes every variant look fine.

- **Existing page** (default): render the variants on the existing route, gated by a `?variant=` search param, keeping its data fetching, params and auth; only the rendering swaps. Something new that would naturally live inside a page (a dashboard section, a settings card, a step in a flow) mounts inside that host page.
- **New page** (last resort, only once you've confirmed no existing page could host it: a new top-level surface, an unembeddable flow): a throwaway route under `/prototype/<name>`, following the project's routing convention with no new top-level structure, `prototype` in its path or filename, same `?variant=` param.

## 1. Plan

Make **3 variants** by default, at most 5. Write the plan in one line at the prototype's location or as a top-of-file comment: "Three variants of the settings page, switchable via `?variant=`, on the existing `/settings` route."

## 2. Draft the variants

Each variant serves the page's purpose with the data it has, uses the project's component library and styling, and exports a clear name (`VariantA`, `VariantB`). Variants differ in **structure**: layout, information hierarchy, primary affordance, not colour or copy. When two come out similar, redo one with explicit "do not use a card grid" guidance. Share small parts (a `<Header>`), never the `<Layout>`: each variant is free to discard it. A variant that must mutate points at a stub.

## 3. Wire the switcher

One switcher on the route, adapted to the project's framework; on an existing page, data fetching stays above it and only the rendered subtree changes. Keep this hook-in to a few lines, and read `?variant=` in a way that needs no test change:

```tsx
const variant = searchParams.get('variant') ?? 'A';
return (
  <>
    {variant === 'A' && <VariantA {...data} />}
    {variant === 'B' && <VariantB {...data} />}
    {variant === 'C' && <VariantC {...data} />}
    <PrototypeSwitcher variants={['A','B','C']} current={variant} />
  </>
);
```

## 4. Build the floating bar

One shared component, wherever the project keeps shared UI: a fixed bar at bottom-centre with a left arrow (previous, wrapping), a label (variant key plus any exported name: `B (Sidebar layout)`) and a right arrow (next, wrapping).

- Arrows update the search param through the framework's router (`router.replace` on Next, `navigate` on React Router), so a variant is shareable and survives reload.
- `←`/`→` keys cycle too, except while an `<input>`, `<textarea>` or `[contenteditable]` has focus.
- Visually distinct from the design under review (high-contrast pill, subtle shadow).
- Hidden in production builds: gate on `process.env.NODE_ENV !== 'production'` or equivalent.

## 5. Hand it over

Surface the URL and the `?variant=` keys. Feedback like "the header from B with the sidebar from C" is the design the user wants.

## 6. Capture and clean up

Record the winner and why, per rule 6 in [SKILL.md](SKILL.md). Copy the full variant set to `/tmp/scratch/<repo-name>/prototype/<name>/`, then:

- **Existing page**: fold the winner into the page; remove the losing variants and the switcher.
- **New page**: promote the winner to a real route; remove the throwaway route and the switcher.

Rewrite the winner to production standard as you fold it in.

## Anti-patterns

- **Variants that differ only in colour or copy.** That's a tweak, not a prototype. Real variants disagree about structure.
- **Sharing too much code between variants.** A shared `<Header>` is fine; a shared `<Layout>` defeats the point. Each variant should be free to throw out the layout.
- **Wiring variants to real mutations.** Read-only prototypes are fine. If a variant needs to mutate, point it at a stub: the question is "what should this look like", not "does the backend work".
- **Promoting the prototype directly to production.** The variant code was written under prototype constraints (no tests, minimal error handling). Rewrite it properly when you fold it in.
