---
name: angular
stack: angular
scope: project
globs: **/*.ts, **/*.html, **/*.scss, **/*.css
description: Angular hard rules for files in Angular projects.
---

# Angular rules
Details and examples: load skills `angular` + `typescript` + `frontend-core`. Check `@angular/core` version first: below v21 (unsupported) stop and propose `ng update`.

MUST
- Follow the folder layout in skill `angular` `references/structure.md`: `core/`, `shared/`, `features/<f>/{pages,ui,data}`; features never import each other (eslint-plugin-boundaries); tests under `test/`. Existing project: keep its layout and test location; never move files unasked.
- Only APIs stable in the installed version (table in skill `angular`); developer-preview/experimental (incl. resources and Signal Forms on v21) only after asking.
- Standalone components; signals (`signal`, `computed`, `linkedSignal`); `input()`/`output()`/`model()`; `inject()`.
- Built-in control flow `@if`/`@for (...; track id)`/`@switch`/`@defer`.
- OnPush (explicit on v21, default on v22); host bindings in `host: {}`; `[class.x]`/`[style.x]` bindings.
- Keep `strictTemplates` and strict compiler options on. Typed forms (Signal Forms on v22, typed Reactive Forms on v21).
- Loading UI = skeleton with the content's layout (also in `@defer` `@placeholder`/`@loading`); refresh keeps data + `aria-busy`; submit = disabled button + "Saving…"; uploads = `<progress>`.
- No new runtime package without asking; Angular built-ins first (`HttpClient`, forms, router, `@defer`, pipes, `animate.enter`/`animate.leave`); CDK/Material only if installed.
- Functional guards, interceptors, resolvers; lazy-loaded routes.
- Validate HTTP responses with Zod in the API service unless the generated client is trusted.

NEVER
- Spinners. Reading resource `value()` without `hasValue()`. `@angular/animations` in new code.
- NgModules for new code; `standalone: true`; `@Input`/`@Output`/`@HostBinding`/`@HostListener` decorators.
- `*ngIf`/`*ngFor`, `CommonModule`, `ngClass`/`ngStyle`, `$any()` in templates.
- `effect()` to copy signals; `signal.mutate`; `subscribe` without `takeUntilDestroyed`; `bypassSecurityTrust*` on user data; `withFetch()` on v22.
