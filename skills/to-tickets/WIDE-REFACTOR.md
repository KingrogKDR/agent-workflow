# Wide refactors

The exception to vertical slicing: one mechanical change whose **blast radius** fans across the codebase, so no tracer bullet can land green. Sequence it **expand–contract**:

1. **Expand**: add the new form beside the old, so nothing breaks.
2. **Migrate**: move call sites in batches sized by blast radius (per package, per directory), each its own ticket blocked by the expand. CI stays green because the old form still exists.
3. **Contract**: delete the old form once no caller remains, in a ticket blocked by every migrate batch.

When even the batches can't stay green alone, keep the sequence but put them on a shared integration branch, all blocking a final integrate-and-verify ticket; green is promised only there.
