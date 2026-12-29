---
name: react
stack: react
scope: project
globs: **/*.tsx, **/*.ts
description: React hard rules for files in React projects.
---

# React rules
Details and examples: load skills `react` + `typescript` + `frontend-core`. Check `react`/`next` versions first: React below 19 (unsupported) stop and propose the upgrade.

MUST
- Follow the folder layout in skill `react` `references/structure.md`: `app/`, `features/<f>/{api,components,hooks,routes}`, shared `components/ lib/ utils/`; features never import each other; tests under `test/`. Existing project: keep its layout and test location; never move files unasked.
- Function components with a named props type; `.tsx` only; extend natives with `ComponentProps<'x'>`.
- Only stable APIs of the installed React/Next.js version; `unstable_`/canary/experimental APIs or Next `experimental` options only after asking.
- Hooks only at top level; keep `react-hooks` lint on with `exhaustive-deps`.
- No new runtime package without asking; built-ins first (tables in skills `typescript` + `frontend-core`). react-hook-form, TanStack Query, store libs: only if already installed.
- Derive values during render; server data via the installed query lib / framework loader / server components, else one fetch hook per resource (skill `react`); URL state in search params.
- RSC (Next.js App Router): Server Components by default; `'use client'` only on interactive leaves; server-to-client props serializable; Server Functions authenticate, authorize and parse input with Zod.
- Forms: React 19 `<form action>` + `useActionState` + Zod (react-hook-form + `zodResolver` only if installed).
- Loading UI = skeleton with the content's layout (`isPending`, `<Suspense fallback>`, `loading.tsx`); refetch keeps data + `aria-busy`; submit = disabled button + "Saving…"; uploads = `<progress>`.
- Stable ids as `key`. Error and empty states for every request.
- Patched React RSC / Next.js versions only (floors in skill `react` Security floor). Page/filter/sort change shows the skeleton.

NEVER
- Spinners. `'use client'` on pages/layouts.
- `React.FC`, class components, `.jsx`, `any`/`as` on props or API data.
- Fetching in `useEffect` when a query lib/loader exists; copying server data into `useState`; `useEffect` to sync derived state.
- Manual `useMemo`/`useCallback` when React Compiler is enabled.
- Index keys on dynamic lists; `dangerouslySetInnerHTML` with user data; importing server-only code into client components.
