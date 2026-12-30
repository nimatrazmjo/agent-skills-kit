---
name: react
description: React 19+ patterns — function components, hooks rules, state placement, server-state with a query library, skeleton loading states, forms, Server vs Client Components (Next.js App Router), stable APIs per React version, testing with Testing Library. Use when writing, changing, or reviewing React or Next.js code (*.tsx/*.jsx, react in package.json). Not React Native/Expo.
---

# React

Folder layout (feature-based, Next.js variant, tests in `test/`): read `references/structure.md`. Repo-level layout: skill `project-structure`.

**Builds on `typescript`** (strict+, no `any`/casts, Zod at boundaries, typescript-eslint, Prettier, pnpm, Vitest). Load it too. Same for `frontend-core`. If a skill named here is not installed, say so. `.tsx` only, no `.jsx`. Loading-state policy: `frontend-core` (skeleton, never a spinner).

First check package.json: `react` version, `next` (App Router if `app/` dir), React Compiler (`babel-plugin-react-compiler`), data lib (`@tanstack/react-query`, `swr`), form lib (`react-hook-form`), state lib (`zustand`, `redux`). Follow what the project already uses; if a data/form/state lib is missing, don't add it: use the native way below or ask. Built-ins before packages: tables in `typescript` + `frontend-core`. Use the newest stable API of that React version (table below).

## Security floor (check before writing code)
- RSC apps: `react-server-dom-*` >= 19.0.9 / 19.1.10 / 19.2.9 / 19.3.1 on its line (RCE, [GHSA-xqc2-xf4c-x3h3](https://github.com/advisories/GHSA-xqc2-xf4c-x3h3)).
- Next.js >= 15.5.31 / 16.5.2 (Dec 2026: Server Action credential leak, DoS, XSS; plus earlier RCE fixes). 16.4.x got no patch: move to 16.5.
- These floors date from 2026-12: run `pnpm audit`, tell the user about anything below a patched version and propose the patch upgrade.
- Never render user-controlled URLs without a scheme check (`https:`, `http:`, `mailto:`). More: `frontend-core` Security.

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
  - fetching data (use the installed query lib / framework loader / server component; with none of these, the fetch hook below is the one allowed effect fetch).
- Memoization: with React Compiler enabled, don't add `useMemo`/`useCallback`/`memo` by hand. Without it, add only for measured problems or stable deps to memoized children.

## State placement
1. Derived value -> compute in render.
2. Local UI -> `useState` / `useReducer`.
3. Shared by a subtree -> lift up or context (context for low-frequency values: theme, auth user).
4. Server data -> the installed query lib (TanStack Query / SWR), framework loader or Server Components; none installed: one fetch hook per resource (below). Never copy fetched data into another `useState`.
5. App-wide client state (only if truly global) -> the project's store (zustand/redux) if it has one, else context + `useReducer`; ask before adding a store lib.
6. URL state (filters, page, tab) -> search params.

## Data fetching + loading states
```tsx
// TanStack Query: only if already installed
export function useOrders(status: OrderStatus) {
  return useQuery({
    queryKey: ['orders', status],
    queryFn: async () => OrderPage.parse(await api.orders.list({ status })),
  });
}
export function OrderList({ status }: { status: OrderStatus }) {
  const query = useOrders(status);
  return (
    <>
      {/* always mounted, outside the busy region, so the text gets announced */}
      <p role="status" className="sr-only">{query.isPending ? 'Loading orders…' : ''}</p>
      <OrderRows query={query} />
    </>
  );
}
function OrderRows({ query }: { query: UseQueryResult<OrderPage> }) {
  const { data, isPending, isFetching, error } = query;
  if (isPending) return <OrderListSkeleton rows={5} />; // no data for this key yet
  if (!data) return <ErrorBanner error={error} />;
  if (!data.items.length) return <p>No orders</p>;
  // background refetch: keep the data on screen, mark busy (no skeleton)
  // a failed refetch keeps `data` and sets `error`: show both
  return (
    <>
      {error && <ErrorBanner error={error} />}
      <ul aria-busy={isFetching}>
        {data.items.map((o) => <li key={o.id}>{o.number}</li>)}
      </ul>
    </>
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
      {Array.from({ length: rows }, (_, i) => <Skeleton key={i} height="2.5rem" />)}
    </div>
  );
}
```
Mutations: `useMutation` + `queryClient.invalidateQueries({ queryKey: ['orders'] })`. Suspense: `<Suspense fallback={<OrderListSkeleton rows={5} />}>`. Page, filter and sort changes show the skeleton (`frontend-core`): key the boundary by them (`<Suspense key={status}>`), don't wrap them in `startTransition`/`useDeferredValue`. Use those only to refresh the same view while keeping it on screen.

Errors: each feature route has an error boundary with a retry (Next.js: `error.tsx`).

No query lib and no framework loader (ask before adding TanStack Query for caching/dedupe):
```tsx
type OrdersLoad = Exclude<Load<OrderPage>, { status: 'idle' }>; // this hook is never idle
type Orders = { load: OrdersLoad; refreshing: boolean; reload: () => void };

export function useOrders(status: OrderStatus): Orders {
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState<{ status: OrderStatus; version: number; load: OrdersLoad }>();
  useEffect(() => {
    const ctrl = new AbortController();
    const run = async (): Promise<OrdersLoad> => {
      try {
        const res = await fetch(`/api/orders?${new URLSearchParams({ status })}`, { signal: ctrl.signal });
        if (!res.ok) throw new Error(`HTTP ${String(res.status)}`);
        return { status: 'ok', data: OrderPage.parse(await res.json()) };
      } catch (e: unknown) {
        return { status: 'error', error: e instanceof Error ? e : new Error(String(e)) };
      }
    };
    void run().then((load) => {
      if (!ctrl.signal.aborted) setResult({ status, version, load }); // stale/aborted responses ignored
    });
    return () => {
      ctrl.abort();
    };
  }, [status, version]);
  // loading is derived in render: no synchronous setState in the effect (lint: set-state-in-effect)
  const current = result?.status === status ? result : undefined;
  const stale = current !== undefined && current.version !== version;
  // retry after an error shows the skeleton; refresh after success keeps the data
  const load: OrdersLoad = !current || (stale && current.load.status === 'error') ? { status: 'loading' } : current.load;
  const reload = (): void => {
    setVersion((v) => v + 1); // retry button, and after a mutation
  };
  return { load, refreshing: stale && load.status === 'ok', reload };
}
```
Render with an exhaustive `switch (load.status)`: `loading` -> skeleton, `error` -> banner + retry (`reload`), `ok` -> list with `aria-busy={refreshing}`.

## Server vs Client Components
Only with an RSC framework (e.g. Next.js App Router). Before writing or reviewing such code, read `references/rsc.md` (boundary table, serializable props, Server Functions, Next.js 16).
- Server Components by default; `'use client'` only on interactive leaves.
- Server Functions are public endpoints: authenticate, authorize, Zod-parse inside each.

## Stable APIs by React version (team policy: stable only)
| Since | Use in new code |
|---|---|
| 19.0 | Actions: `<form action={fn}>`, `useActionState`, `useFormStatus`, `useOptimistic`; `use`; `ref` as a prop (no `forwardRef`); `<Context value>` as provider; `<title>`/`<meta>`/`<link>` in components |
| 19.2 | `<Activity>` (hide UI but keep state), `useEffectEvent` (needs current `eslint-plugin-react-hooks`), `cacheSignal` (RSC) |
| 19.3 | `<ViewTransition>`, `addTransitionType`, Fragment refs (the browser View Transitions API is only Baseline newly available: check browserslist) |
| Compiler 1.0 | `babel-plugin-react-compiler` stable: no manual memoization |

Supported: React 19+ only (team policy). React 18 or older: stop, tell the user, and propose the upgrade path in the [React 19 upgrade guide](https://react.dev/blog/2024/04/25/react-19-upgrade-guide) (with Next.js: the matching Next.js upgrade guide); no new React 18-style code. Ask first before `unstable_*`/`experimental_*` APIs, `react@canary`/`@experimental` builds, or Next.js options under `experimental` in `next.config`. Don't rewrite working code to new APIs unless asked.

## Forms
- Default (no form lib installed): React 19 `<form action>` + `useActionState` + Zod `safeParse`; field errors from `z.flattenError(...).fieldErrors`; on errors return the submitted `FormData` so values survive React's automatic form reset.
- react-hook-form + `zodResolver` only if the project already has them; ask before adding (e.g. very large or dynamic forms). Form type = `z.infer<typeof Schema>`. Show BE field errors on fields.
- Validate API responses with Zod in the query function (`queryFn: async () => OrderPage.parse(await api.get(...))`) unless a trusted generated client is used.
- Pending submit: disabled button + label, never a spinner. React 19 form actions: `useFormStatus` in a child of the `<form>`; react-hook-form: `formState.isSubmitting`; TanStack: `mutation.isPending`.
```tsx
const NewOrder = z.object({ email: z.email() });
type NewOrderState = {
  errors?: Partial<Record<keyof z.infer<typeof NewOrder>, string[]>>;
  formError?: string;
  submitted?: FormData;
};

async function createOrder(_prev: NewOrderState, formData: FormData): Promise<NewOrderState> {
  const parsed = NewOrder.safeParse(Object.fromEntries(formData));
  if (!parsed.success) return { errors: z.flattenError(parsed.error).fieldErrors, submitted: formData };
  try {
    await api.orders.create(parsed.data); // Next.js: same function in a 'use server' file + auth check
  } catch (e: unknown) {
    // toFormErrors (yours): API error body -> { errors } or { formError }; rethrows the unexpected
    return { ...toFormErrors(e), submitted: formData };
  }
  // refresh the list here: reload() / invalidateQueries / updateTag
  return {}; // success: React resets the form
}

export function NewOrderForm() {
  const [state, formAction] = useActionState(createOrder, {});
  const old = (name: string): string => {
    const value = state.submitted?.get(name); // string | File | null | undefined
    return typeof value === 'string' ? value : '';
  };
  return (
    <form action={formAction}>
      {state.formError && <p role="alert">{state.formError}</p>}
      <label htmlFor="email">Email</label>
      <input id="email" name="email" type="email" required defaultValue={old('email')}
        aria-invalid={state.errors?.email ? true : undefined} aria-describedby="email-error" />
      <p id="email-error">{state.errors?.email?.[0]}</p>
      <SubmitButton />
    </form>
  );
}

function SubmitButton() {
  const { pending } = useFormStatus(); // must render inside <form action={...}>
  return <button type="submit" disabled={pending}>{pending ? 'Saving…' : 'Save'}</button>;
}
```

## Lists and keys
- `key` = stable id. Never index for reorderable/filterable lists (static skeleton rows are fine).

## Testing
- Vitest + React Testing Library (+ `@testing-library/jest-dom` matchers): query by role/label, `userEvent`, assert visible output. MSW for HTTP.
- Lint: typescript-eslint `strictTypeChecked` + `eslint-plugin-react-hooks` + `eslint-plugin-jsx-a11y` (ESLint version: see `typescript` Lint).

## Do not
Class components (new code) · fetch in `useEffect` when a query lib/framework loader exists · derived state in `useState` · `useEffect` chains · index keys on dynamic lists · spinners (use skeletons / disabled + label) · skeleton on refetch when data is already shown · `'use client'` on pages/layouts · functions or class instances as props from server to client · Server Functions without auth + Zod · `unstable_`/canary/experimental APIs without asking · packages for what the platform/framework does (tables in `typescript`/`frontend-core`) · adding react-hook-form, TanStack Query or a store lib without asking · `dangerouslySetInnerHTML` with user data · mutating state/props · `any` / `as` casts on props or API data · `React.FC` · `.jsx` files · disabling hooks lint.
