# Angular folder structure (feature-based)

For new projects. Existing project: follow its layout and test location; never move files unasked.

Follows the Angular style guide: organize by feature area, hyphenated file names that match the class (`user-profile.ts` for `UserProfile`, v20+ style without `.component` suffix — keep the existing suffix convention in projects that already use it, don't mix).

```
apps/web/ (or repo root)
  src/
    main.ts
    index.html
    styles.scss                     # global styles + design tokens only
    environments/                   # if used; prefer runtime config for deployables
    app/
      app.ts  app.html  app.config.ts  app.routes.ts
      core/                         # app-wide singletons, imported only by app.* and features
        auth/        auth.ts  auth-guard.ts  auth-interceptor.ts
        http/        error-interceptor.ts  api-base-url.ts (InjectionToken)
        layout/      shell.ts  header.ts  nav.ts
        error-handling/
      shared/                       # reusable, feature-agnostic; no data services, no feature imports
        ui/          button/  dialog/  data-table/  skeleton/   (presentational only; skeleton = shared loading primitive)
        directives/  pipes/  utils/  (pure functions, one concern per file)
        models/      (truly shared types only)
      features/
        orders/
          orders.routes.ts          # lazy-loaded from app.routes.ts
          pages/                    # routed, smart: inject stores/services
            order-list-page.ts  order-detail-page.ts
          ui/                       # presentational: input()/output() only
            order-row.ts  order-status-badge.ts  order-list-skeleton.ts   # skeleton matches the list layout
          data/                     # state + API for this feature
            orders-api.ts           # HttpClient + Zod parsing
            orders-store.ts         # signals store (providedIn: 'root' or route-level providers)
            order.schema.ts         # Zod schemas + z.infer types
          orders-guards.ts          # functional guards for this feature (if any)
        customers/ ...
      api/                          # generated OpenAPI client (do not edit by hand)
  test/
    unit/app/...                    # mirrors src/app, *.spec.ts
    e2e/                            # Playwright
    support/                        # test helpers, factories, MSW handlers
  public/                           # static assets
  angular.json  tsconfig.json  tsconfig.app.json  tsconfig.spec.json (include: ["test/**/*.ts"])
  eslint.config.mjs  package.json
```

Rules
- `features/*` never import other features; share via `shared/` (UI/utils) or `core/` (services), or promote to `packages/*`.
- `shared/` never imports `core/` or `features/`. `core/` may import `shared/`.
- Only pages and feature container components inject stores/services; `ui/` components are pure.
- Feature routes in `<feature>.routes.ts`, lazy-loaded with `loadChildren`.
- Tests live in `test/` (project decision); set `"skipTests": true` in `angular.json` schematics so the CLI doesn't generate co-located specs, and point both configs at `test/`. The `@angular/build:unit-test` `include` is relative to the project source root (`src/`), not the workspace: use `"include": ["../test/**/*.spec.ts"]` in `angular.json`; `tsconfig.spec.json` paths are relative to the tsconfig (`test/**/*.ts`). Run the tests once and check the file count is not zero.
- Enforce boundaries with eslint-plugin-boundaries (see `project-structure` §5).
