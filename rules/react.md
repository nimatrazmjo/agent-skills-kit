---
name: react
stack: react
scope: project
globs: **/*.tsx, **/*.ts
description: React hard rules for files in React projects.
---

# React rules
Details and examples: load skills `react` + `typescript`.

MUST
- Follow the folder layout in skill `react` `references/structure.md`: `app/`, `features/<f>/{api,components,hooks,routes}`, shared `components/ lib/ utils/`; features never import each other; tests under `test/`.
- Function components with a named props type; `.tsx` only; extend natives with `ComponentProps<'x'>`.
- Hooks only at top level; keep `react-hooks` lint on with `exhaustive-deps`.
- Derive values during render; server data via the query lib / framework loader / server components; URL state in search params.
- Forms: react-hook-form + `zodResolver`; Server Actions parse input with Zod.
- Stable ids as `key`. Loading, error and empty states for every request.

NEVER
- `React.FC`, class components, `.jsx`, `any`/`as` on props or API data.
- Fetching in `useEffect` when a query lib/loader exists; copying server data into `useState`; `useEffect` to sync derived state.
- Manual `useMemo`/`useCallback` when React Compiler is enabled.
- Index keys on dynamic lists; `dangerouslySetInnerHTML` with user data; importing server-only code into client components.
