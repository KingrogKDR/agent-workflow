# Mocking

Mock only at **system boundaries**: external APIs (payment, email), time and randomness. Everything you control, your own modules and internal collaborators included, runs for real. For databases and the filesystem, follow [`../testing/KINDS.md`](../testing/KINDS.md) (prod DB engine and temp directories, never mocked clients or file wrappers).

Shape each boundary so it mocks easily:

1. **Inject the dependency** rather than constructing it inside:

   ```typescript
   // Easy to mock
   function processPayment(order, paymentClient) {
     return paymentClient.charge(order.total);
   }

   // Hard to mock
   function processPayment(order) {
     const client = new StripeClient(process.env.STRIPE_KEY);
     return client.charge(order.total);
   }
   ```

2. **Expose one function per operation** (SDK-style), not one generic fetcher, so each mock returns one typed shape with no conditional setup and a test shows which endpoints it exercises:

   ```typescript
   // GOOD
   const api = {
     getUser: (id) => fetch(`/users/${id}`),
     getOrders: (userId) => fetch(`/users/${userId}/orders`),
     createOrder: (data) => fetch('/orders', { method: 'POST', body: data }),
   };

   // BAD: the mock needs conditional logic per endpoint
   const api = {
     fetch: (endpoint, options) => fetch(endpoint, options),
   };
   ```
