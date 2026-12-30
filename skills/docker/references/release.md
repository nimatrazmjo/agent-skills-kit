# Image tags and releases

For new pipelines. Existing repo: keep its scheme unless asked. Flow (git tags, environments): skill `renovate`.

- **Semver only**: `api:1.4.2`. Dev/staging get pre-releases: `api:1.5.0-rc.1`. CI builds and pushes only for a version tag (`v1.5.0-rc.1`); PR/main builds = build + test + scan, no push.
- **Release = retag the tested rc, no rebuild**: `docker buildx imagetools create --prefer-index=false --tag <reg>/api:1.5.0 <reg>/api:1.5.0-rc.1` (same digest, so scans and signatures still apply). Code changed after the rc: cut a new rc.
- **Push each tag once**, never overwrite. Turn on tag immutability where the registry has it (ECR `IMMUTABLE`, Artifact Registry immutable tags, Docker Hub immutable tags, GitLab immutable tag rules). ACR: lock each release (`az acr repository update -n <reg> --image api:1.5.0 --write-enabled false`). GHCR has none: CI fails if `docker buildx imagetools inspect <reg>/api:<version>` already finds the tag.
- No `latest`, branch or git-sha tags. The commit SHA goes in the `org.opencontainers.image.revision` label (semver `+build` metadata is not valid in a Docker tag).
- Multi-arch with `docker buildx build --platform linux/amd64,linux/arm64` if needed.
- Scan + SBOM + sign: see `devsecops`. At build time: `docker buildx build --provenance=mode=max --sbom=true` (`mode=max` records build args: no secrets in them).
