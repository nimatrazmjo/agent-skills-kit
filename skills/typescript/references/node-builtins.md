# Node built-ins before packages

| Need | Built-in (stable since) | Instead of |
|---|---|---|
| Load `.env` locally | `node --env-file=.env` / `process.loadEnvFile()` (24.10) | dotenv |
| Restart on change | `node --watch` (22.0) | nodemon |
| Small CLI flags | `util.parseArgs` | yargs, commander (keep them for large CLIs already using them) |
| Colored terminal text | `util.styleText` (22.13) | chalk, kleur |
| Find files | `fs.glob` / `fsPromises.glob` (24.0) | glob, fast-glob |
| Copy / delete trees | `fsPromises.cp(src, dst, { recursive: true })` (22.3), `fsPromises.rm(p, { recursive: true, force: true })` | fs-extra, rimraf, ncp |
| Hashing, random tokens | `node:crypto` (`createHash`, `randomBytes`, `randomUUID`) | md5, uuid |
Not stable in Node 24 (ask first): `node:sqlite` (release candidate), test runner watch mode. Frameworks keep their own ways (Nest `ConfigModule` for env).
