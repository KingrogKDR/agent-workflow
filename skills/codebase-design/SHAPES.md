# Deep and shallow modules, drawn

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

## Testable interfaces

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
