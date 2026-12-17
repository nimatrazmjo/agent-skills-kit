---
name: angular
stack: angular
scope: project
globs: **/*.ts, **/*.html, **/*.scss, **/*.css
description: Angular hard rules for files in Angular projects.
---

# Angular rules
Details and examples: load skills `angular` + `typescript`. Check `@angular/core` version first.

MUST
- Follow the folder layout in skill `angular` `references/structure.md`: `core/`, `shared/`, `features/<f>/{pages,ui,data}`; features never import each other (eslint-plugin-boundaries); tests under `test/`.
- Standalone components; signals (`signal`, `computed`, `linkedSignal`); `input()`/`output()`/`model()`; `inject()`.
- Built-in control flow `@if`/`@for (...; track id)`/`@switch`/`@defer`.
- OnPush (explicit below v22); host bindings in `host: {}`; `[class.x]`/`[style.x]` bindings.
- Keep `strictTemplates` and strict compiler options on. Typed forms (Signal Forms v22+ or typed Reactive Forms).
- Functional guards, interceptors, resolvers; lazy-loaded routes.
- Validate HTTP responses with Zod in the API service unless the generated client is trusted.

NEVER
- NgModules for new code; `standalone: true` (v19+); `@Input`/`@Output`/`@HostBinding`/`@HostListener` decorators.
- `*ngIf`/`*ngFor`, `CommonModule`, `ngClass`/`ngStyle`, `$any()` in templates.
- `effect()` to copy signals; `signal.mutate`; `subscribe` without `takeUntilDestroyed`; `bypassSecurityTrust*` on user data.
