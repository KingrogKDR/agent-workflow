# MAP.md format

Holds only what was verified against the code; a prediction never enters it unchecked.

````markdown
# <System name> map

## Services

- **<service>**: <role>. Owns: <data stores and tables>. Exposes: <endpoints, topics>.

## Edges

```mermaid
flowchart LR
  checkout -->|HTTP| payments
  payments -.->|PaymentCaptured| fulfillment
```

Solid arrows are synchronous calls, dotted arrows asynchronous messages, labelled with the protocol or message name.

## Verified at

- **<repo-name>**: `<commit SHA>`
````
