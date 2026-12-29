# Server vs Client Components (only with an RSC framework, e.g. Next.js App Router)
Default is a Server Component. Add `'use client'` only where one of the right-column needs applies.

| Server Component (default) | Client Component (`'use client'`) |
|---|---|
| Fetch data from DB/API close to the source | State and event handlers (`useState`, `onClick`, `onChange`) |
| Use secrets, API keys, tokens | Effects / lifecycle (`useEffect`) |
| Heavy libs used only to render (markdown, syntax highlight): they stay out of the JS bundle | Browser APIs (`window`, `localStorage`, `navigator`) |
| Static content, SEO, fast first paint, streaming with `<Suspense>` | Custom hooks using the above; context providers; libs built on hooks/context (TanStack Query, react-hook-form, charts) |

Boundary rules:
- `'use client'` marks a module boundary: everything that file imports is client code too. Put it on interactive leaves (`SearchBox`, `AddToCartButton`), never on pages/layouts.
- A client file never imports a Server Component; pass server content into client components as `children` or JSX props.
- Server -> client props must be serializable: primitives, plain objects, arrays, `Map`/`Set`, `Date`, typed arrays, Promises (read with `use`), JSX, Server Functions. Not: other functions, class instances, unregistered symbols.
- Server-only code (DB, secrets) starts with `import 'server-only'`.
- Mutations: Server Functions (`'use server'`, a.k.a. Server Actions). They are reachable by direct POST: authenticate, authorize, parse input with Zod inside every one; return only what the UI needs.
- After a mutation, refresh what's shown (Next 16, in the Server Function): `updateTag(tag)` (read-your-own-writes), `revalidatePath(path)`, `refresh()` (uncached data only), or `revalidateTag(tag, 'max')` (stale-while-revalidate; second argument required).
- Context providers: one client `providers.tsx`, rendered in the root layout around `children`.
- Next.js loading UI: route-level `loading.tsx` returns the feature skeleton; finer parts get `<Suspense fallback={<Skeleton… />}>`. With `cacheComponents` on, request-time data must sit inside `<Suspense>` or `'use cache'`.

Don't use Server Components when:
- There is no RSC framework (Vite SPA, plain React Router SPA): everything is client; data via TanStack Query; no `'use client'` needed.
- The widget is interactive most of the time (editor, canvas, drag and drop, live filters): make it a client component and give it initial data from a server parent.

Next.js 16
- `middleware.ts` is renamed `proxy.ts` (export `proxy`). It is not the only auth check: authorize in Server Functions and data access too.
- `params`, `searchParams`, `cookies()`, `headers()` are async: `await` them.
- `error.tsx` (client component) per route segment; `not-found.tsx` with `notFound()`. Retry button calls `retry()` (stable 16.3: re-fetches and re-renders); `reset()` only clears error state. Before 16.3 check the installed version's props.
