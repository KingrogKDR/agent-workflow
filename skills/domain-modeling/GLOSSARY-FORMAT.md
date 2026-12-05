# GLOSSARY.md format

```md
# {Context Name}

{One or two sentences: what this context is and why it exists.}

## Language

**Order**:
{One or two sentences defining the term}
_Avoid_: Purchase, transaction

**Invoice**:
A request for payment sent to a customer after delivery.
_Avoid_: Bill, payment request

**Customer**:
A person or organization that places orders.
_Avoid_: Client, buyer, account
```

## Rules

- **Be opinionated**: of several words for one concept, pick the best and list the rest under `_Avoid_`.
- **Keep definitions tight**: one or two sentences defining what the term IS, not what it does.
- **Project terms only**: before adding a term, ask whether it is unique to this context; general programming concepts (timeouts, error types, utility patterns) stay out however much the project uses them.
- **Group terms under subheadings** when natural clusters emerge; one cohesive area stays a flat list.

## GLOSSARY-MAP.md

For a multi-context repo, at the root: each context, where it lives, and how contexts relate.

```md
# Glossary Map

## Contexts

- [Ordering](./src/ordering/GLOSSARY.md): receives and tracks customer orders
- [Billing](./src/billing/GLOSSARY.md): generates invoices and processes payments
- [Fulfillment](./src/fulfillment/GLOSSARY.md): manages warehouse picking and shipping

## Relationships

- **Ordering → Fulfillment**: Ordering emits `OrderPlaced` events; Fulfillment consumes them to start picking
- **Fulfillment → Billing**: Fulfillment emits `ShipmentDispatched` events; Billing consumes them to generate invoices
- **Ordering ↔ Billing**: Shared types for `CustomerId` and `Money`
```
