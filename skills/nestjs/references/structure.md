# NestJS folder structure (modular, hexagonal for complex modules)

```
apps/api/ (or repo root)
  src/
    main.ts                          # bootstrap: security middleware, shutdown hooks
    app.module.ts                    # APP_PIPE, APP_FILTER, APP_GUARD providers
    config/                          # env.schema.ts (Zod), config module
    common/                          # cross-cutting: filters/, guards/, interceptors/, decorators/, pipes/
    database/                        # ORM module, migrations/, seed/
    modules/
      customers/                     # SIMPLE module (CRUD-ish): flat layering
        customers.module.ts
        customers.controller.ts
        customers.service.ts
        customers.repository.ts
        dto/  create-customer.dto.ts  customer.response.ts
        entities/ customer.entity.ts
      orders/                        # COMPLEX module: hexagonal
        orders.module.ts             # wires ports -> adapters
        domain/                      # pure TS, NO @nestjs/* or ORM imports
          order.ts                   # aggregate with invariants
          order-status.ts  money.ts  # value objects
          order.repository.ts        # port (interface + plain Symbol token)
          errors.ts
        application/                 # use cases; depends on domain only (+ ports)
          place-order.use-case.ts
          cancel-order.use-case.ts
          get-order.query.ts
          ports/ payment-gateway.port.ts
        infrastructure/              # adapters: ORM repo, HTTP clients, mappers
          prisma-order.repository.ts
          stripe-payment.gateway.ts
          order.mapper.ts
        interface/                   # HTTP layer
          orders.controller.ts
          dto/ place-order.dto.ts  order.response.ts
  test/
    unit/modules/...                 # mirrors src
    e2e/  orders.e2e-spec.ts
    support/
  vitest.config.ts (include test/unit/**)  vitest.config.e2e.ts (include test/e2e/**)
  nest-cli.json  tsconfig.json  tsconfig.build.json  eslint.config.mjs  package.json
```

When to use hexagonal (otherwise keep the simple module)
- Real business rules/invariants (state machines, pricing, approvals), multiple adapters for one port (payment providers), long-lived core domain, or logic that must be testable without Nest/DB.
- Ask the user before converting an existing simple module.

Dependency rules (enforce with eslint-plugin-boundaries)
- `domain` imports nothing outside itself (no Nest, no ORM, no class-validator).
- `application` -> `domain` (+ its own ports). `infrastructure` -> `application`, `domain`. `interface` -> `application` (+ DTOs).
- Modules talk to each other via exported providers (a service or port) of the owning module, never by importing its internals or entities.
- `common/` and `config/` never import from `modules/`.
