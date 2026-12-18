---
name: react
description: React (18/19) patterns — function components, hooks rules, state placement, server-state with a query library, skeleton loading states, forms, Server vs Client Components (Next.js App Router), stable APIs per React version, testing with Testing Library. Use when writing, changing, or reviewing React or Next.js code (*.tsx/*.jsx, react in package.json).
---

# React

Folder layout (feature-based, Next.js variant, tests in `test/`): read `references/structure.md`. Repo-level layout: skill `project-structure`.

**Builds on `typescript`** (strict+, no `any`/casts, Zod at boundaries, typescript-eslint, Prettier, pnpm, Vitest). Load it too. `.tsx` only, no `.jsx`. Loading-state policy: `frontend-core` (skeleton, never a spinner).

First check package.json: `react` version, `next` (App Router if `app/` dir), React Compiler (`babel-plugin-react-compiler`), data lib (`@tanstack/react-query`, `swr`), form lib (`react-hook-form`), state lib (`zustand`, `redux`). Follow what the project already uses. Use the newest stable API of that React version (table below).

## Components
- Function components with a named props type: `type OrderRowProps = { order: Order; onSelect: (id: OrderId) => void }`; `function OrderRow({ order, onSelect }: OrderRowProps)`. No `React.FC`.
- Extend native elements with `ComponentProps<'button'>`; children as `ReactNode`; events typed (`ChangeEvent<HTMLInputElement>`); generic components (`function Select<T>(props: SelectProps<T>)`) instead of `any`.
- Typed hooks: `useState<Order | null>(null)`, `useReducer` with a discriminated-union action type, `useRef<HTMLDivElement>(null)`. Typed context with a guard hook that throws if the provider is missing.
- One component per file for exported components.
- Props down, callbacks up. Composition (`children`, slots as props) over config props / inheritance.
- Keep components pure: same props/state => same JSX; no side effects during render.
- Custom hooks (`useXxx`) for reusable stateful logic; they return data + actions, not JSX.

## Hooks rules
- Only call hooks at top level of components/hooks. Keep `eslint-plugin-react-hooks` on; don't silence `exhaustive-deps`.
- `useEffect` is for syncing with external systems (subscriptions, DOM APIs, non-React widgets). NOT for:
  - deriving state (compute during render),
  - reacting to events (do it in the event handler),
  - fetching data (use query lib / framework loader / server component).
- Memoization: with React Compiler enabled, don't add `useMemo`/`useCallback`/`memo` by hand. Without it, add only for measured problems or stable deps to memoized children.

## State placement
1. Derived value -> compute in render.
2. Local UI -> `useState` / `useReducer`.
3. Shared by a subtree -> lift up or context (context for low-frequency values: theme, auth user).
4. Server data -> TanStack Query / SWR / framework loader. Never copy server data into `useState`.
5. App-wide client state -> the project's store (zustand/redux) only if truly global.
6. URL state (filters, page, tab) -> search params.

## Data fetching + loading states (TanStack Query)
```tsx
export function useOrders(status: OrderStatus) {
  return useQuery({
    queryKey: ['orders', status],
    queryFn: async () => OrderPage.parse(await api.orders.list({ status })),
  });
}
export function OrderList({ status }: { status: OrderStatus }) {
  const { data, isPending, isFetching, error } = useOrders(status);
  if (isPending) return <OrderListSkeleton rows={5} />; // no data for this key yet
  if (error) return <ErrorBanner error={error} />;
  if (!data.items.length) return <p>No orders</p>;
  // background refetch: keep the data on screen, mark busy (no skeleton)
  return (
    <ul aria-busy={isFetching}>
      {data.items.map((o) => <li key={o.id}>{o.number}</li>)}
    </ul>
  );
}

// components/ui/skeleton.tsx — shared primitive (styles: frontend-core)
export function Skeleton({ width = '100%', height = '1rem' }: { width?: string; height?: string }) {
  return <div aria-hidden="true" className="skeleton" style={{ width, height }} />;
}
// features/orders/components/order-list-skeleton.tsx — same row height as <li>
export function OrderListSkeleton({ rows }: { rows: number }) {
  return (
    <div aria-busy="true">
      <span className="sr-only">Loading orders…</span>
      {Array.from({ length: rows }, (_, i) => <Skeleton key={i} height="2.5rem" />)}
    </div>
  );
}
```
Mutations: `useMutation` + `queryClient.invalidateQueries({ queryKey: ['orders'] })`. Suspense: `<Suspense fallback={<OrderListSkeleton rows={5} />}>`; wrap updates that would re-suspend shown content in `startTransition` (or `useDeferredValue`) so React keeps the old UI instead of the fallback.

## Server vs Client Components (only with an RSC framework, e.g. Next.js App Router)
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
- Context providers: one client `providers.tsx`, rendered in the root layout around `children`.
- Next.js loading UI: route-level `loading.tsx` returns the feature skeleton; finer parts get `<Suspense fallback={<Skeleton… />}>`. With `cacheComponents` on, request-time data must sit inside `<Suspense>` or `'use cache'`.

Don't use Server Components when:
- There is no RSC framework (Vite SPA, plain React Router SPA): everything is client; data via TanStack Query; no `'use client'` needed.
- The widget is interactive most of the time (editor, canvas, drag and drop, live filters): make it a client component and give it initial data from a server parent.

## Stable APIs by React version (team policy: stable only)
| Since | Use in new code |
|---|---|
| 19.0 | Actions: `<form action={fn}>`, `useActionState`, `useFormStatus`, `useOptimistic`; `use`; `ref` as a prop (no `forwardRef`); `<Context value>` as provider; `<title>`/`<meta>`/`<link>` in components |
| 19.2 | `<Activity>` (hide UI but keep state), `useEffectEvent` (needs current `eslint-plugin-react-hooks`), `cacheSignal` (RSC) |
| 19.3 | `<ViewTransition>`, `addTransitionType` |
| Compiler 1.0 | `babel-plugin-react-compiler` stable: no manual memoization |

On React 18 use the 18 APIs (`forwardRef`, `Context.Provider`, no Actions hooks). Ask first before `unstable_*`/`experimental_*` APIs, `react@canary`/`@experimental` builds, or Next.js options under `experimental` in `next.config`. Don't rewrite working code to new APIs unless asked.

## Forms
- react-hook-form + `zodResolver` (`@hookform/resolvers/zod`); form type = `z.infer<typeof Schema>`. Show BE field errors on fields.
- Validate API responses with Zod in the query function (`queryFn: async () => OrderPage.parse(await api.get(...))`) unless a trusted generated client is used.
- Pending submit: disabled button + label, never a spinner. React 19 form actions: `useFormStatus` in a child of the `<form>`; react-hook-form: `formState.isSubmitting`; TanStack: `mutation.isPending`.
```tsx
function SubmitButton() {
  const { pending } = useFormStatus(); // must render inside <form action={...}>
  return <button type="submit" disabled={pending}>{pending ? 'Saving…' : 'Save'}</button>;
}
```

## Lists and keys
- `key` = stable id. Never index for reorderable/filterable lists (static skeleton rows are fine).

## Testing
- Vitest + React Testing Library (+ `@testing-library/jest-dom` matchers): query by role/label, `userEvent`, assert visible output. MSW for HTTP.
- Lint: typescript-eslint `strictTypeChecked` + `eslint-plugin-react-hooks` + `eslint-plugin-jsx-a11y`.

## Do not
Class components (new code) · fetch in `useEffect` when a query lib/framework loader exists · derived state in `useState` · `useEffect` chains · index keys on dynamic lists · spinners (use skeletons / disabled + label) · skeleton on refetch when data is already shown · `'use client'` on pages/layouts · functions or class instances as props from server to client · Server Functions without auth + Zod · `unstable_`/canary/experimental APIs without asking · `dangerouslySetInnerHTML` with user data · mutating state/props · `any` / `as` casts on props or API data · `React.FC` · `.jsx` files · disabling hooks lint.
