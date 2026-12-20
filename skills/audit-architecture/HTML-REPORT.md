# HTML report

One self-contained static file. The only scripts are the Tailwind CDN and the Mermaid ESM import; no app code, no interactivity beyond Mermaid's rendering. Use Mermaid for graph-shaped relationships (call graphs, dependencies, sequences) and hand-built divs and inline SVG for editorial visuals (mass diagrams, cross-sections, collapses); mix the two so the report doesn't look generic.

## Scaffold

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Architecture review for {{repo name}}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script type="module">
      import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
      mermaid.initialize({ startOnLoad: true, theme: "neutral", securityLevel: "loose" });
    </script>
    <style>
      .seam { stroke-dasharray: 4 4; }
      .leak { stroke: #dc2626; }
      .deep { background: linear-gradient(135deg, #0f172a, #1e293b); }
    </style>
  </head>
  <body class="bg-stone-50 text-slate-900 font-sans">
    <main class="max-w-5xl mx-auto px-6 py-12 space-y-12">
      <header>...</header>
      <section id="candidates" class="space-y-10">...</section>
      <section id="top-recommendation">...</section>
    </main>
  </body>
</html>
```

## Header

Repo name, date and a compact legend: solid box = module, dashed line = seam, red arrow = leakage, thick dark box = deep module. No introduction: straight into the candidates.

## Candidate card

One `<article>` per candidate. The diagram carries the weight; when it needs a paragraph to be understood, redraw it.

- **Title**: short, naming the deepening ("Collapse the Order intake pipeline").
- **Badges**: recommendation strength (`Strong` emerald, `Worth exploring` amber, `Speculative` slate) and dependency category (`in-process`, `local-substitutable`, `ports & adapters`, `mock`).
- **Files**: the files and modules involved, `font-mono text-sm`.
- **Before / After diagram**: the centrepiece, two columns side by side, showing the shallowness and the deepening.
- **Problem**: one sentence on the friction.
- **Solution**: one sentence on what changes.
- **Wins**: bullets of 6 words or fewer, each naming a gain in glossary terms, including how tests improve: "locality: bugs concentrate in one module", "leverage: one interface, N call sites", "Tests hit one interface".
- **ADR callout**, when a candidate contradicts an ADR: one line in an amber-tinted box.

## Diagram patterns

Pick the pattern that fits each candidate, and vary them across the report.

- **Mermaid graph**: `flowchart` or `graph` for call flow and dependencies ("X calls Y calls Z"); sequence diagrams for "before: 6 round-trips; after: 1". Wrap it in a Tailwind card; `classDef` colours leakage edges red and the deep module dark:

  ```html
  <div class="rounded-lg border border-slate-200 bg-white p-4">
    <pre class="mermaid">
      flowchart LR
        A[OrderHandler] --> B[OrderValidator]
        B --> C[OrderRepo]
        C -.leak.-> D[PricingClient]
        classDef leak stroke:#dc2626,stroke-width:2px;
        class C,D leak
    </pre>
  </div>
  ```

- **Hand-built boxes and arrows**: bordered `<div>` modules, with inline SVG `<line>`/`<path>` arrows positioned absolutely over a relative container. Use it when Mermaid's layout fights you, and for an "after" of one thick-bordered deep module with greyed-out internals.
- **Cross-section**, for layered shallowness: stacked bands (`h-12 border-l-4`) for the layers a call passes through; before, six thin do-nothing layers; after, one thick band labelled with the consolidated responsibility.
- **Mass diagram**, for an interface as wide as its implementation: two rectangles per module, interface and implementation; before, nearly equal heights; after, a short interface over a tall implementation.
- **Call-graph collapse**: before, the call tree as nested boxes; after, one box with the now-internal calls faded inside.

## Style

- Editorial, not corporate dashboard: generous whitespace; `font-serif` headings optional with stone/slate.
- One accent (emerald or indigo), plus red for leakage and amber for warnings.
- Diagrams about 320px tall, so before and after sit side by side without scrolling.
- Module labels in diagrams use `text-xs uppercase tracking-wider`, reading as schematic.

## Top recommendation

One larger card: the candidate to tackle first, one sentence on why, and an anchor link to its card.

## Tone

Plain, concise English with the architecture nouns and verbs exactly as the codebase-design glossary has them; reach for one of its terms before inventing one. Write in the register of "Order intake module is shallow: interface nearly matches the implementation", "Pricing leaks across the seam", "Two adapters justify the seam: HTTP in prod, in-memory in tests". Name gains in glossary terms rather than "easier to maintain" or "cleaner code". Make every sentence that can be a bullet a bullet, cut every bullet that can go, and state each point without hedging.
