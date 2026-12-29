# React folder structure (feature-based)

For new projects. Existing project: follow its layout and test location; never move files unasked.

Vite SPA shown; Next.js App Router differences below.

```
apps/web/ (or repo root)
  src/
    main.tsx                        # entry: providers + router
    app/
      providers.tsx                 # QueryClientProvider, theme, auth, error boundary
      router.tsx                    # routes; lazy() per feature page
      app.tsx
    features/
      orders/
        api/                        # query keys, query/mutation hooks, fetchers with Zod parsing
          orders-api.ts  use-orders.ts  order.schema.ts
        components/                 # feature-only components (presentational + containers)
          order-list.tsx  order-row.tsx  order-list-skeleton.tsx   # skeleton matches the list layout
        hooks/                      # feature-only hooks (non-data)
        routes/                     # page components for this feature
          orders-page.tsx  order-detail-page.tsx
        stores/                     # client state for this feature (only if needed)
        types.ts
        index.ts                    # public API of the feature (pages/routes only)
      customers/ ...
    components/                     # shared presentational UI only (design-system level), no feature imports or feature logic
      ui/  layout/  form/           # ui/skeleton.tsx = shared loading primitive
    hooks/                          # shared generic hooks
    lib/                            # configured libraries: api client, query client, i18n
    config/                         # typed env (Zod), constants
    utils/                          # pure helpers, one concern per file
    types/                          # truly global types
    assets/
  test/
    unit/  integration/  e2e/  support/ (MSW handlers, render helpers, factories)
  public/
  index.html  vite.config.ts  vitest.config.ts (include: ["test/**/*.test.{ts,tsx}"])
  tsconfig.json  eslint.config.mjs  package.json
```

Rules
- Import direction: `app` -> `features` -> shared (`components`, `hooks`, `lib`, `utils`, `types`, `config`). Shared never imports features.
- Features don't import each other; compose them in `app/` (router/pages) or lift shared parts to `components/`/`lib/`.
- Import a feature only through its `index.ts`.
- Server state stays in `features/*/api` hooks; no global store for server data.

Next.js App Router
```
src/
  app/                              # routing only: layout.tsx, page.tsx, loading.tsx, error.tsx, route.ts
    (marketing)/  (dashboard)/orders/page.tsx  -> renders features/orders
  features/<feature>/{components,server,actions,api}/   # server/ = server-only data access ('server-only')
  components/ lib/ ...
```
Keep `app/` thin; logic lives in `features/`. Server Actions in `features/<f>/actions/` with Zod parsing. `loading.tsx` only renders the feature skeleton (`<OrderListSkeleton />`).
