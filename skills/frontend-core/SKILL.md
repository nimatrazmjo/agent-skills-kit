---
name: frontend-core
description: Framework-neutral frontend rules (accessibility, state placement, API client, forms, errors, performance, testing). Use together with the angular or react skill for any UI work.
---

# Frontend Core

Folder layout: framework skill `references/structure.md`; repo layout: skill `project-structure`.

Framework-specific patterns are in `angular` / `react`; language rules in `typescript` (always load it for FE work). This file only holds rules that are true for both.

## Structure
- Feature-first folders (see framework `references/structure.md`); features never import each other (lint-enforced).
- Components: presentational (inputs in, events out, no data fetching) vs container/page (fetches, owns state).

## Data and API
- One typed API client per backend, generated from the OpenAPI spec when possible (see `api-contract`). No hand-written URLs scattered in components.
- Every request has loading, error, and empty states in the UI.
- Map backend error shape to field errors in forms and a toast/banner for the rest.

## State
- Keep state as local as possible. Server state (cache of API data) is separate from UI state.
- Derive, don't duplicate: compute values from source state instead of syncing copies.

## Accessibility (WCAG 2.2 AA)
- Semantic HTML first (`button`, `a`, `label`, `nav`, `main`). ARIA only when no native element fits.
- Every input has a label; errors linked with `aria-describedby`.
- Keyboard: everything reachable and operable; visible focus; focus moved to dialogs and back.
- Color contrast >= 4.5:1 for text.

## Performance
- Lazy-load routes. Optimize images (sizes, lazy). Avoid large deps for small helpers.

## Testing
- Unit/component tests through user-visible behaviour (role/label queries), not internals.
- Mock HTTP at the network boundary (e.g. MSW or framework HTTP testing tools), not the component's services.
- E2E (Playwright) for critical flows only.
