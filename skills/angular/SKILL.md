---
name: angular
description: Angular (v17+) patterns — standalone components, signals, input()/output()/model(), built-in control flow, inject(), OnPush, lazy routes, typed forms, HttpClient, testing. Use when writing, changing, or reviewing Angular code (files with @Component, @Injectable, *.component.ts, angular.json present).
---

# Angular (modern, v17+)

Folder layout (feature-based, core/shared/features, tests in `test/`): read `references/structure.md`. Repo-level layout: skill `project-structure`.

**Builds on `typescript`** (strict+, no `any`/casts, Zod at boundaries, typescript-eslint, Prettier, pnpm). Load it too.

First read `@angular/core` version in package.json. Rules below marked (vN+) apply only from that version.

## TypeScript specifics for Angular
- `tsconfig.json` `angularCompilerOptions`: `strictTemplates: true`, `strictInjectionParameters: true`, `strictInputAccessModifiers: true`, `extendedDiagnostics` errors on. Never turn these off.
- Typed everything: `input.required<Order>()`, `output<OrderId>()`, `signal<Load<Order[]>>(...)`, typed Reactive/Signal forms (no `UntypedFormGroup`).
- HTTP responses are `unknown` until validated: parse with a Zod schema in the API service (`map(res => OrderList.parse(res))`), or use a generated client the team trusts.
- Lint: angular-eslint flat configs (`tsRecommended`, `templateRecommended`, `templateAccessibility`) combined with typescript-eslint `strictTypeChecked`.

## Components
- Standalone only, no NgModules for new code. (v19+) standalone is the default: do NOT write `standalone: true`.
- Change detection OnPush. (v22+) it is the default: do NOT set it explicitly; below v22 set `changeDetection: ChangeDetectionStrategy.OnPush`.
- Inputs/outputs: `input()`, `input.required()`, `output()`, two-way `model()`. Not `@Input`/`@Output` decorators.
- DI: `private readonly api = inject(OrdersApi);` not constructor params.
- Host bindings in the `host: {}` metadata, not `@HostBinding`/`@HostListener`.
- Import only the directives/pipes used (`DatePipe`, `RouterLink`), never `CommonModule`.
- `[class.x]` / `[style.x]` bindings, not `ngClass` / `ngStyle`.
- Small and single purpose; presentational components have no injected data services.

```ts
@Component({
  selector: 'app-order-list',
  imports: [DatePipe, RouterLink],
  template: `
    @if (orders.isLoading()) { <app-spinner /> }
    @else if (orders.error()) { <app-error [error]="orders.error()" /> }
    @else {
      @for (o of orders.value(); track o.id) {
        <a [routerLink]="[o.id]">{{ o.number }} · {{ o.createdAt | date }}</a>
      } @empty { <p>No orders</p> }
    }
  `,
})
export class OrderListComponent {
  readonly status = input<OrderStatus>('open');
  private readonly api = inject(OrdersApi);
  readonly orders = rxResource({          // check: resource APIs' stability depends on version
    params: () => ({ status: this.status() }),
    stream: ({ params }) => this.api.list(params),
  });
}
```
If the project's version lacks `resource`/`rxResource`, use `toSignal(...)` or a service holding signals.

## Templates
- Built-in control flow `@if` / `@for (...; track id)` / `@switch` / `@defer`. Not `*ngIf` / `*ngFor`.
- `track` must be a stable id, never `$index` for mutable lists.
- No function calls in templates except signal reads; use `computed()`.

## State
- Local state: `signal()`; derived: `computed()`; multi-source synced state: `linkedSignal()`.
- `set()` / `update()`; never mutate the object inside a signal.
- `effect()` only for side effects to non-Angular things (localStorage, logging, 3rd-party libs). Never to copy one signal into another.
- RxJS stays for streams (websockets, debounce search). Bridge with `toSignal` / `toObservable`. Unsubscribe with `takeUntilDestroyed()`.
- Shared feature state: a `@Injectable({ providedIn: 'root' })` store service exposing readonly signals. Use NgRx SignalStore only if the project already does.

## Routing
- `provideRouter(routes, withComponentInputBinding())`; lazy features with `loadComponent` / `loadChildren`.
- Functional guards/resolvers (`CanActivateFn`), not class guards.

## Forms
- (v22+) prefer Signal Forms (`@angular/forms/signals`) for new forms. Otherwise typed Reactive Forms (`FormBuilder.nonNullable`). Not template-driven.
- Map backend field errors onto controls.

## HTTP
- `provideHttpClient(withInterceptors([authInterceptor, errorInterceptor]))` — functional interceptors.
- One API service per resource, typed from the OpenAPI spec (generated client preferred).

## Testing
- Check the configured runner (`angular.json` test builder) and follow it. New projects: Vitest if the project's Angular version supports the Vitest builder; ask before migrating an existing Karma/Jest setup.
- `TestBed` with `provideHttpClientTesting()`, set inputs with `fixture.componentRef.setInput()`.
- Query by role/text (Angular Testing Library if installed).

## Do not
`NgModule` for new code · `standalone: true` (v19+) · `@Input/@Output` decorators · `*ngIf/*ngFor` · `CommonModule` · `ngClass/ngStyle` · `effect` to sync signals · `signal.mutate` · manual `subscribe` without `takeUntilDestroyed` · `any` / `$any()` in templates · disabling `strictTemplates` · `bypassSecurityTrust*` on user data.
