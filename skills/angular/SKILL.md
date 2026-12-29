---
name: angular
description: Angular (v21+, supported versions only) patterns — standalone components, signals, input()/output()/model(), built-in control flow, @defer, inject(), OnPush, zoneless, resources and Signal Forms (v22), skeleton loading states, lazy routes, HttpClient, testing. Use when writing, changing, or reviewing Angular code (files with @Component, @Injectable, *.component.ts, angular.json present).
---

# Angular (v21+)

Folder layout (feature-based, core/shared/features, tests in `test/`): read `references/structure.md`. v21 store: `references/v21-store.md`; test example: `references/testing.md`. Repo-level layout: skill `project-structure`.

**Builds on `typescript`** (strict+, no `any`/casts, Zod at boundaries, typescript-eslint, Prettier, pnpm). Load it too. Same for `frontend-core`. If a skill named here is not installed, say so. Loading-state policy: `frontend-core` (skeleton, never a spinner).

## Version first (team policy: supported versions, stable APIs only)
Read `@angular/core` in package.json.
- Below v21 (out of support): stop. Tell the user and propose `ng update`, one major at a time (`ng update @angular/cli@^N @angular/core@^N`). Write code only after they decide.
- v21 (LTS) / v22 (active): follow the table. Developer-preview or experimental APIs (e.g. `pendingUntilEvent`, router `nonBlocking`, `resourceFromSnapshots`): ask first.

| API | v21 | v22+ |
|---|---|---|
| `signal`, `computed`, `linkedSignal`, `effect`, `input`/`output`/`model`, signal queries, `toSignal`/`toObservable`, control flow, `@defer`, `@let` | stable | stable |
| Zoneless | default (existing zone apps: keep unless asked) | default |
| Vitest (`@angular/build:unit-test`) | stable, default for new projects | same |
| OnPush | set `changeDetection: ChangeDetectionStrategy.OnPush` | default: don't set it |
| `resource` / `rxResource` / `httpResource` | experimental: ask, else store service (`references/v21-store.md`) | stable: use |
| Signal Forms (`@angular/forms/signals`) | experimental: ask, else typed Reactive Forms | stable: prefer for new forms |
| HTTP backend | XHR default (`withFetch()` opt-in) | fetch default; `withFetch()` deprecated; `withXhr()` only for upload progress, never in SSR |

## Built-ins first (team policy: ask before any new runtime package)
Angular already ships these; don't add a package for them:
- HTTP: `HttpClient` (no axios). State: signals + store services (no NgRx unless installed). Forms: Reactive/Signal Forms (no form libs). Lazy UI: `@defer`. Images: `NgOptimizedImage`. Formatting: `DatePipe`, `CurrencyPipe`, `DecimalPipe`, `PercentPipe`. Streams: RxJS (`debounceTime`, ...).
- Animations: `animate.enter` / `animate.leave` + CSS classes (stable since v20.2). `@angular/animations` is deprecated: not in new code.
- `@angular/cdk`, Angular Material, other UI kits: only if already installed; ask before adding.
- Platform APIs (Intl, `<dialog>`, `IntersectionObserver`, ...): tables in `typescript` and `frontend-core`.

## TypeScript specifics for Angular
- `tsconfig.json` `angularCompilerOptions`: `strictTemplates: true`, `strictInjectionParameters: true`, `strictInputAccessModifiers: true`, `extendedDiagnostics` errors on. Never turn these off.
- Typed everything: `input.required<Order>()`, `output<OrderId>()`, `signal<Load<Order[]>>(...)`, typed Reactive/Signal forms (no `UntypedFormGroup`).
- HTTP responses are `unknown` until validated: parse with a Zod schema in the API service (`map(res => Orders.parse(res))`), or use a generated client the team trusts.
- Lint: angular-eslint flat configs (`tsRecommended`, `templateRecommended`, `templateAccessibility`) combined with typescript-eslint `strictTypeChecked`.

## Components
- Standalone only (the default): no NgModules for new code, do NOT write `standalone: true`.
- Change detection OnPush (see table: explicit on v21, default on v22).
- Inputs/outputs: `input()`, `input.required()`, `output()`, two-way `model()`. Not `@Input`/`@Output` decorators.
- DI: `private readonly api = inject(OrdersApi);` not constructor params.
- Host bindings in the `host: {}` metadata, not `@HostBinding`/`@HostListener`.
- Import only the directives/pipes/components used (`DatePipe`, `RouterLink`), never `CommonModule`.
- `[class.x]` / `[style.x]` bindings, not `ngClass` / `ngStyle`.
- Small and single purpose; presentational components have no injected data services.

```ts
const toStatus = (v: unknown): OrderStatus => (v === 'closed' ? 'closed' : 'open');

@Component({
  selector: 'app-order-list',
  imports: [DatePipe, RouterLink, OrderListSkeleton, ErrorBanner],
  // v21: add changeDetection: ChangeDetectionStrategy.OnPush
  template: `
    <p role="status" class="sr-only">
      @if (orders.isLoading() && !orders.hasValue()) { Loading orders… }
    </p>
    <section aria-labelledby="orders-title" [attr.aria-busy]="orders.isLoading()">
      <h2 id="orders-title">Orders</h2>
      @if (orders.error(); as error) {
        <app-error-banner [error]="error" />
      } @else if (orders.hasValue()) {
        <!-- 'reloading' keeps the value: data stays, no skeleton -->
        @for (o of orders.value(); track o.id) {
          <a [routerLink]="[o.id]">{{ o.number }} · {{ o.createdAt | date }}</a>
        } @empty { <p>No orders</p> }
      } @else if (orders.isLoading()) {
        <app-order-list-skeleton [rows]="5" />
      }
    </section>
  `,
})
export class OrderList {
  // route/query binding passes raw strings, or undefined when absent: transform handles both
  readonly status = input<OrderStatus, unknown>('open', { transform: toStatus });
  private readonly api = inject(OrdersApi);
  readonly orders = rxResource({ // v22+ stable; on v21 ask, or use a store service (references/v21-store.md)
    params: () => ({ status: this.status() }),
    stream: ({ params }) => this.api.list(params),
  });
}
```
Check `hasValue()` before `value()`: `value()` throws in the `error` status. `isLoading()` is true while loading and reloading.

Skeleton primitive (`shared/ui/skeleton/skeleton.ts`, CSS in `frontend-core`); features compose it (`features/orders/ui/order-list-skeleton.ts`: rows of real-row height; the "Loading orders…" status stays in the list, above):
```ts
@Component({
  selector: 'app-skeleton',
  host: { class: 'skeleton', 'aria-hidden': 'true', '[style.width]': 'width()', '[style.height]': 'height()' },
  template: '',
  // v21: add changeDetection: ChangeDetectionStrategy.OnPush
})
export class Skeleton {
  readonly width = input('100%');
  readonly height = input('1rem');
}
```

## Templates
- Built-in control flow `@if` / `@for (...; track id)` / `@switch` / `@defer`. Not `*ngIf` / `*ngFor`.
- `track` must be a stable id, never `$index` for mutable lists (static skeleton rows are fine).
- No function calls in templates except signal reads; use `computed()`.
- `@defer` placeholders/loading are skeletons; `after`/`minimum` stop flicker. `on viewport` watches the placeholder, so it needs a single root element:
```html
@defer (on viewport) {
  <app-order-chart />
} @placeholder {
  <app-skeleton height="16rem" />
} @loading (after 100ms; minimum 500ms) {
  <app-skeleton height="16rem" />
}
```

## State
- Local state: `signal()`; derived: `computed()`; multi-source synced state: `linkedSignal()`.
- `set()` / `update()`; never mutate the object inside a signal.
- `effect()` only for side effects to non-Angular things (localStorage, logging, 3rd-party libs). Never to copy one signal into another.
- RxJS stays for streams (websockets, debounce search). Bridge with `toSignal` / `toObservable`. Unsubscribe with `takeUntilDestroyed()`.
- Shared feature state: a `@Injectable({ providedIn: 'root' })` store service exposing readonly signals. Use NgRx SignalStore only if the project already does.

## Routing
- `provideRouter(routes, withComponentInputBinding())`; lazy features with `loadComponent` / `loadChildren`.
- Input binding sets unmatched inputs to `undefined`, overriding defaults (v22 opt-out: `unmatchedInputBehavior: 'undefinedIfStale'`). URL values are unvalidated strings: parse in an input `transform`.
- Functional guards/resolvers (`CanActivateFn`), not class guards.

## Forms
- v22: prefer Signal Forms for new forms: `model = signal<NewOrder>({ email: '' })`, `orderForm = form(this.model, (p) => { required(p.email); email(p.email); })`, template `[formField]="orderForm.email"` (import `FormField`), errors from `orderForm.email().errors()`, send with `submit(orderForm, ...)`. v21: typed Reactive Forms (`FormBuilder.nonNullable`). Not template-driven.
- v22 wiring: `form(model, schema, { submission: { action: async (f) => { ... } } })` + `<form [formRoot]="orderForm">` (import `FormRoot`): prevents page reload, validates, runs the action. No hand-wired `(submit)`.
- Map backend field errors onto controls.
- Pending submit: disabled button + label, never a spinner. Signal Forms: `[disabled]="orderForm().submitting()"`; Reactive Forms: a `saving` signal set around the request.
```html
<button type="submit" [disabled]="orderForm().submitting()">
  @if (orderForm().submitting()) { Saving… } @else { Save }
</button>
```

## SSR (only if the project has `@angular/ssr`)
- No `window`/`document`/`localStorage` during render: use `afterNextRender()` or an injected abstraction.
- Keep hydration on (`provideClientHydration()`); direct DOM manipulation breaks it.
- Never put per-user data in module-level state on the server.
- `security.allowedHosts` (angular.json) or `NG_ALLOWED_HOSTS`: list real hosts, never `'*'`. `trustProxyHeaders`: only behind a proxy you control that overwrites them; name the headers.

## HTTP
- `provideHttpClient(withInterceptors([authInterceptor, errorInterceptor]))` — functional interceptors. v22: no `withFetch()` (deprecated, fetch is the default).
- One API service per resource, typed from the OpenAPI spec (generated client preferred).
- `HttpClient` XSRF is only the client half: the backend must set the `XSRF-TOKEN` cookie and verify the `X-XSRF-TOKEN` header.
- Route guards are UX, not authorization: the server enforces access.
- Upload progress (`<progress [value]="loaded()" [max]="total()">`): `observe: 'events'` + v21 `reportProgress: true` (XHR default), v22 `reportUploadProgress: true` with `provideHttpClient(withXhr())` (the fetch backend throws).

## Testing
- Vitest is the default runner (v21+). Existing Karma/Jest setup: keep it; ask before migrating (the Karma-to-Vitest migration tool is experimental).
- `TestBed` with `provideHttpClientTesting()`, set inputs with `fixture.componentRef.setInput()`.
- Query by role/text (Angular Testing Library if installed).
- Zoneless: `await fixture.whenStable()`, not `fakeAsync`/`tick` (they need zone.js); for timers use Vitest fake timers.
- Test loading, error and empty states; end HTTP tests with `HttpTestingController.verify()`. Example: `references/testing.md`.
- Before done: `ng build`, `ng test --watch=false`, `ng lint` (if configured). Angular CLI MCP (`npx @angular/cli mcp`: `search_documentation`, `get_best_practices`), if set up, answers version questions.

## Do not
Code for Angular < v21 before the user decides on the upgrade · new runtime packages without asking (incl. CDK/Material) · `@angular/animations` in new code · experimental/developer-preview APIs without asking (incl. resources and Signal Forms on v21) · `NgModule` for new code · `standalone: true` · `@Input/@Output` decorators · `*ngIf/*ngFor` · `CommonModule` · `ngClass/ngStyle` · spinners (use skeletons / disabled + label) · reading `value()` without `hasValue()` · `effect` to sync signals · `signal.mutate` · manual `subscribe` without `takeUntilDestroyed` · `withFetch()` on v22 · `withXhr()` in SSR · `any` / `$any()` in templates · disabling `strictTemplates` · `bypassSecurityTrust*` on user data.
