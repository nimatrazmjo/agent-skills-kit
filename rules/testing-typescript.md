---
name: testing-typescript
stack: typescript
scope: file
globs: **/*.spec.ts, **/*.test.ts, **/*.spec.tsx, **/*.test.tsx, **/*.e2e-spec.ts
description: Testing hard rules for TypeScript test files.
---

# TypeScript testing rules
Details: skills `typescript` + the framework skill (`angular`, `react`, `nestjs`) + `frontend-core`/`backend-core`.

MUST
- Tests live in `test/unit` (mirrors `src/`), `test/integration`, `test/e2e`; helpers in `test/support`. Never co-locate specs in `src/`.
- Vitest (Angular: the runner configured in `angular.json`). Tests are TypeScript under the same strict rules.
- Test behaviour through public APIs: UI by role/label/text (Testing Library), HTTP by real requests (supertest / test client).
- Arrange-Act-Assert; one behaviour per test; descriptive names (`it('returns 404 when order is missing')`).
- Mock at the network boundary (MSW for FE, provider overrides for Nest), not internal functions.
- Deterministic: fake timers for time, seeded data, no shared mutable state between tests.
- Typed test data factories; cover every error status in the API contract.

NEVER
- `.only` / `.skip` committed; `any` in tests; snapshot tests as the only assertion.
- Asserting implementation details (private state, call counts of internals) instead of output.
- Real external network calls; sleeps (`setTimeout`) to wait for async work.
