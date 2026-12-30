# Release workflow (rc build, retag on final)

`vX.Y.Z-rc.N` builds and pushes once; `vX.Y.Z` on the same commit retags it. Replace `OWNER/api` (lowercase) and every `X.Y.Z`. Restrict who can create `v*` tags (tag ruleset).

```yaml
name: release
on:
  push:
    tags: ['v[0-9]+.[0-9]+.[0-9]+-rc.[0-9]+', 'v[0-9]+.[0-9]+.[0-9]+']
permissions: {}
defaults: { run: { shell: bash } }
concurrency:
  group: release-${{ github.ref }}
  cancel-in-progress: false
env:
  IMAGE: ghcr.io/OWNER/api
jobs:
  image:
    runs-on: ubuntu-24.04
    timeout-minutes: 30
    environment: release
    permissions:
      contents: read
      packages: write
      id-token: write       # OIDC: attestation signing, cloud registry login
      attestations: write
    steps:
      - uses: actions/checkout@vX.Y.Z
        with: { persist-credentials: false, fetch-depth: 0 }   # tags needed to find the rc
      - name: Log in
        env:
          TOKEN: ${{ github.token }}
        run: echo "$TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
      - name: Refuse to overwrite a tag
        run: |
          if docker buildx imagetools inspect "$IMAGE:${GITHUB_REF_NAME#v}" >/dev/null 2>&1; then
            echo "tag already pushed"; exit 1
          fi
      - name: Build (rc only, no cache)
        if: contains(github.ref_name, '-rc.')
        run: docker build -t "$IMAGE:${GITHUB_REF_NAME#v}" .
      # scan here, before the push (skill `devsecops`)
      - name: Push rc
        id: push
        if: contains(github.ref_name, '-rc.')
        run: |
          docker push "$IMAGE:${GITHUB_REF_NAME#v}"
          ref=$(docker image inspect --format '{{index .RepoDigests 0}}' "$IMAGE:${GITHUB_REF_NAME#v}")
          echo "digest=${ref#*@}" >> "$GITHUB_OUTPUT"
      - uses: actions/attest-build-provenance@vX.Y.Z   # private repos need a plan with attestations
        if: contains(github.ref_name, '-rc.')
        with:
          subject-name: ${{ env.IMAGE }}
          subject-digest: ${{ steps.push.outputs.digest }}
      - name: Retag the tested rc (final only, no rebuild)
        if: ${{ !contains(github.ref_name, '-rc.') }}
        run: |
          rc=$(git tag --points-at "$GITHUB_SHA" --list "$GITHUB_REF_NAME-rc.*" --sort=-v:refname | head -n1)
          [ -n "$rc" ] || { echo "no rc tag on this commit"; exit 1; }
          docker buildx imagetools create --prefer-index=false --tag "$IMAGE:${GITHUB_REF_NAME#v}" "$IMAGE:${rc#v}"
```
Deploy jobs follow with `needs: image` and `environment: staging` (rc) or `production` (final, required reviewers).
