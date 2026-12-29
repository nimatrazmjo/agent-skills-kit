---
name: frontend-core
description: Framework-neutral frontend rules — accessibility (WCAG 2.2 AA), loading/skeleton states, forms, errors, state placement, API client, frontend security (XSS, CSP, token storage), performance, testing. Use together with the angular or react skill for any UI work, including HTML, CSS/SCSS and component styling.
---

# Frontend Core

Folder layout: framework skill `references/structure.md`; repo layout: skill `project-structure`.

Framework-specific patterns are in `angular` / `react`; language rules in `typescript` (always load it for FE work). This file only holds rules that are true for both.

## Structure
- Feature-first folders (see framework `references/structure.md`); features never import each other (lint-enforced).
- Components: presentational (inputs in, events out, no data fetching) vs container/page (fetches, owns state).

## Data and API
- One typed API client per backend, generated from the OpenAPI spec when possible (see `api-contract`). No hand-written URLs scattered in components.
- Every request has loading (skeleton, see below), error, and empty states in the UI.
- Abort or ignore stale requests. Offline/timeout: message + retry. Never auto-retry non-idempotent POSTs.
- 401: re-login, keep a same-origin return URL. 403: say access is denied, no login loop.

## Forms and errors
- Map backend error shape to field errors; toast/banner for the rest. Never render raw server errors.
- On failure keep the input; mark fields `aria-invalid`; focus the first invalid one. Block double submit.
- Unexpected render errors: error boundary (framework's) with retry.

## Loading states (team policy: skeleton everywhere, never a spinner)
- Content loading (page, list, table, card, deferred section): a skeleton with the same layout and size as the real content, so nothing shifts when data arrives.
- Skeleton when there is nothing to show yet: first load, and every page, filter or sort change (team policy: the list area shows the skeleton; don't keep the previous page on screen, e.g. no TanStack `placeholderData: keepPreviousData`). When data is on screen and only refreshes (refetch, reload, polling), keep it and set `aria-busy="true"`; never flash back to the skeleton.
- One shared primitive (`Skeleton` in the shared UI folder, or the design system's skeleton if the project already has one); no skeleton package. Each feature composes it into a skeleton of its own layout (`OrderListSkeleton`).
- Accessibility: skeleton shapes `aria-hidden="true"`; the loading region `aria-busy="true"` until content is in. What loads ("Loading orders…") goes in a visually hidden, always-mounted `role="status"` outside the busy region (text inside it, or inserted with its container, may not be announced).
- Debounce typed search/filter input before updating the query/URL (no skeleton per keystroke).
- Motion: pulse/shimmer off under `prefers-reduced-motion: reduce`.
- Actions (submit/save/delete): no spinner and no skeleton. Disable the control, change its label ("Saving…"), keep the form visible.
- Upload/export with known size: `<progress value max>` bar with text ("45%"), not a spinner.

```css
.skeleton { display: block; background: var(--skeleton-bg, #e5e7eb); border-radius: var(--radius-sm, 4px); animation: skeleton-pulse 1.5s ease-in-out infinite; }
@keyframes skeleton-pulse { 50% { opacity: 0.5; } }
@media (prefers-reduced-motion: reduce) { .skeleton { animation: none; } }
.sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
```

## Built-ins before packages (team policy: ask before any new runtime package)
JS/Intl/fetch table: skill `typescript`. Same browser rule: Baseline widely available or inside the project's browserslist.

| Need | Built-in | Instead of |
|---|---|---|
| Skeleton loader | `.skeleton` CSS + small `Skeleton` component (above) | react-loading-skeleton, ngx-skeleton-loader |
| Modal dialog | `<dialog>` + `showModal()`: top layer, `::backdrop`, rest of page inert, Esc closes | modal libraries |
| Accordion, disclosure | `<details>` / `<summary>` | accordion libraries |
| Animations | CSS transitions/`@keyframes`, Web Animations `el.animate()`; Angular `animate.enter`/`animate.leave` | animation libraries, `@angular/animations` (deprecated) |
| Lazy images, in-view, infinite scroll | `loading="lazy"`, `IntersectionObserver` | lazysizes, observer wrapper libraries |
| Layout by size | container queries `@container`, `ResizeObserver` | resize-detector libraries, JS breakpoints |
| Copy to clipboard | `navigator.clipboard.writeText()` (HTTPS only) | clipboard.js, copy-to-clipboard |
| Form checks in the browser | `required`, `type`, `min`/`max`, `pattern` + Zod | extra validation libraries |
| Nesting, variables in CSS | CSS nesting, custom properties | a preprocessor added just for these |

Not widely available yet (Baseline "newly" in 2026-12): Popover API, anchor positioning, View Transitions, `content-visibility`, invoker commands (`commandfor`). Use them only if browserslist covers them; else the widely available option above, or ask.

## State
- Keep state as local as possible. Server state (cache of API data) is separate from UI state.
- Derive, don't duplicate: compute values from source state instead of syncing copies.

## Accessibility (WCAG 2.2 AA)
- Semantic HTML first (`button`, `a`, `label`, `nav`, `main`). ARIA only when no native element fits.
- Every input has a label; errors linked with `aria-describedby`.
- Keyboard: everything reachable and operable; visible focus; focus moved to dialogs and back.
- Color contrast >= 4.5:1 for text; 3:1 for large text, UI controls and focus indicators.
- WCAG 2.2: targets >= 24x24 CSS px; sticky headers/footers never hide the focused element; every drag action has a click alternative; don't ask to re-enter data already given; login allows paste and password managers.
- Announce async results (`role="status"` / `aria-live="polite"`). On route change move focus to the new page's heading and update `<title>`.

## Security
- Never put untrusted data into HTML sinks (`innerHTML`, `dangerouslySetInnerHTML`, `bypassSecurityTrust*`). If rich HTML is required, sanitize it (ask before adding a sanitizer package).
- User-controlled URLs: parse with `new URL(value, location.origin)`; allow `http:`/`https:` only (`mailto:` in links). Redirects: resulting `origin` must be own or allowlisted (a scheme check alone is an open redirect).
- Session tokens in `HttpOnly; Secure; SameSite` cookies, not `localStorage`; cookie auth needs CSRF protection. Browser clients use this cookie scheme; bearer tokens (`api-contract` default) are for service/mobile clients. Existing auth: keep it, flag risks.
- No secrets in the bundle: everything shipped to the browser is public (incl. `VITE_*`, `NEXT_PUBLIC_*`).
- Strict CSP with nonces or hashes; Trusted Types where the browsers in scope support it.
- UI checks are not authorization; the server enforces it.

## Performance
- Lazy-load routes. Optimize images (sizes, lazy). Avoid large deps for small helpers.

## Testing
- Unit/component tests through user-visible behaviour (role/label queries), not internals.
- Mock HTTP at the network boundary (e.g. MSW or framework HTTP testing tools), not the component's services.
- E2E (Playwright) for critical flows only.

## Before done (UI changes)
- Reuse existing components and design tokens; no hardcoded colors.
- a11y lint clean (`eslint-plugin-jsx-a11y` / angular-eslint `templateAccessibility`); axe if installed.
- In a browser: loading, empty, error states; keyboard pass; 320px width. Screenshot, or say what went unchecked.
- Tests assert loading, error and empty states.
