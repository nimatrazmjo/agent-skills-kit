---
name: react
description: React (18/19) patterns — function components, hooks rules, state placement, server-state with a query library, forms, Next.js App Router server/client components, testing with Testing Library. Use when writing, changing, or reviewing React or Next.js code (*.tsx/*.jsx, react in package.json).
---

# React

Folder layout (feature-based, Next.js variant, tests in `test/`): read `references/structure.md`. Repo-level layout: skill `project-structure`.

**Builds on `typescript`** (strict+, no `any`/casts, Zod at boundaries, typescript-eslint, Prettier, pnpm, Vitest). Load it too. `.tsx` only, no `.jsx`.

First check package.json: `react` version, `next` (App Router if `app/` dir), React Compiler (`babel-plugin-react-compiler`), data lib (`@tanstack/react-query`, `swr`), form lib (`react-hook-form`), state lib (`zustand`, `redux`). Follow what the project already uses.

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

## Data fetching example (TanStack Query)
```tsx
export function useOrders(status: OrderStatus) {
  return useQuery({ queryKey: ['orders', status], queryFn: () => api.orders.list({ status }) });
}
export function OrderList({ status }: { status: OrderStatus }) {
  const { data, isPending, error } = useOrders(status);
  if (isPending) return <Spinner />;
  if (error) return <ErrorBanner error={error} />;
  if (!data.items.length) return <p>No orders</p>;
  return <ul>{data.items.map(o => <li key={o.id}>{o.number}</li>)}</ul>;
}
```
Mutations: `useMutation` + `queryClient.invalidateQueries({ queryKey: ['orders'] })`.

## Next.js App Router (only if used)
- Server Components by default; add `'use client'` only on leaf components needing state/effects/browser APIs.
- Fetch in server components or route handlers; mutations via Server Actions that parse input with Zod on the server (never trust `FormData` types).
- Never import server-only code (DB, secrets) into client components (`import 'server-only'`).

## React 19 (only if react >= 19)
- `ref` is a normal prop (no `forwardRef` for new code). Forms: `<form action={fn}>`, `useActionState`, `useFormStatus`, `useOptimistic`.

## Forms
- react-hook-form + `zodResolver` (`@hookform/resolvers/zod`); form type = `z.infer<typeof Schema>`. Show BE field errors on fields.
- Validate API responses with Zod in the query function (`queryFn: async () => OrderList.parse(await api.get(...))`) unless a trusted generated client is used.

## Lists and keys
- `key` = stable id. Never index for reorderable/filterable lists.

## Testing
- Vitest + React Testing Library (+ `@testing-library/jest-dom` matchers): query by role/label, `userEvent`, assert visible output. MSW for HTTP.
- Lint: typescript-eslint `strictTypeChecked` + `eslint-plugin-react-hooks` + `eslint-plugin-jsx-a11y`.

## Do not
Class components (new code) · fetch in `useEffect` when a query lib/framework loader exists · derived state in `useState` · `useEffect` chains · index keys on dynamic lists · `dangerouslySetInnerHTML` with user data · mutating state/props · `any` / `as` casts on props or API data · `React.FC` · `.jsx` files · disabling hooks lint.
