# DevSecOps commands

Check the installed tool version (`--help`) first. `$IMAGE` = `registry/name@sha256:...`.

## Scan
```sh
gitleaks git --redact .                 # history
gitleaks dir --redact .                 # working files
trivy fs --severity CRITICAL,HIGH --exit-code 1 .
trivy config --severity CRITICAL,HIGH --exit-code 1 .
trivy image --severity CRITICAL,HIGH --exit-code 1 "$IMAGE"
```

## SBOM and attestation (pushes to the registry: needs approval outside CI)
```sh
trivy image --format spdx-json --output sbom.spdx.json "$IMAGE"
cosign attest --type spdxjson --predicate sbom.spdx.json "$IMAGE"
```

## Sign and verify (keyless, in CI with `id-token: write`)
```sh
cosign sign --yes "$IMAGE"
cosign verify --certificate-identity "$WORKFLOW_IDENTITY" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com "$IMAGE"
```

## GitHub attestations
`actions/attest` (pin by SHA) with `subject-name`, `subject-digest`, optional `sbom-path`; permissions `id-token: write`, `attestations: write`, `artifact-metadata: write`.
```sh
gh attestation verify "oci://$IMAGE" --repo OWNER/REPO \
  --signer-workflow OWNER/REPO/.github/workflows/release.yml
```
