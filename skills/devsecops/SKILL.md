---
name: devsecops
description: Security scanning and supply-chain controls in pipelines — secret scanning (gitleaks), dependency and image scanning (Trivy/Grype), IaC misconfiguration scanning (Checkov/Trivy config/tfsec-style rules), SAST, SBOM generation, image signing and provenance (cosign, SLSA). Use when adding security checks to CI/CD, hardening a pipeline, reviewing infra for security, fixing CVEs or vulnerability alerts, handling leaked or committed secrets, scanner failures or suppressions, or admission signing policies.
---

# DevSecOps

Follow what the project already uses; otherwise these are the common open-source defaults.

## Pipeline gates (order)
| Stage | Check | Typical tool |
|---|---|---|
| pre-commit / PR | secrets | `gitleaks` (pre-commit hook + CI) |
| PR | SAST | CodeQL / Semgrep |
| PR | dependencies (SCA) | `trivy fs`, `osv-scanner`; Renovate update PRs |
| PR | IaC misconfig | `checkov`, `trivy config` (Terraform, K8s, Helm, Dockerfile) |
| PR | Dockerfile lint | `hadolint` |
| build | image vulnerabilities | `trivy image` / `grype` on the built image |
| build | SBOM | `syft` or `trivy image --format cyclonedx` / `spdx-json` |
| release | sign + provenance | `cosign sign` (keyless OIDC), SLSA provenance / build attestations |
| deploy | admission policy | Kyverno (`ValidatingPolicy` / `ImageValidatingPolicy`; `ClusterPolicy` is deprecated) / OPA Gatekeeper: require signed images, non-root, limits |
| scheduled | rescan deployed images | `trivy image` on the digests that run in prod |

Commands (scan, SBOM, sign, verify): `references/commands.md`.

## Rules
- **Gate**: fail the build on any CRITICAL or HIGH finding (vulnerabilities, IaC misconfig, secrets) — e.g. `trivy ... --severity CRITICAL,HIGH --exit-code 1`, gitleaks any finding. Report MEDIUM/LOW without failing.
- **Gating differs per tool**: `semgrep scan` needs `--error`; `grype --fail-on high`; CodeQL findings do not fail the job, block via code-scanning merge protection; `osv-scanner` exits 1 on any severity (accept that, or gate with `trivy`).
- **Existing findings (brownfield)**: run scanners first, report counts, ask the user: fix, baseline with expiry, or block new findings only. Never mass-suppress or add silent ignores to go green.
- **Secrets**: scan with `gitleaks git --redact` (history) / `gitleaks dir --redact` (files); `detect`/`protect` are deprecated. Never print a found secret into logs, chat or commits. Leak found: report it; rotating and history rewrite are the user's call.
- **Checkov**: run it without `--soft-fail` or `--hard-fail-on`; any failed check fails the build. Severities need a Prisma Cloud API key: without one, `--hard-fail-on CRITICAL,HIGH` exits 0 with failures present. For a severity threshold use `trivy config --severity CRITICAL,HIGH --exit-code 1`.
- `--ignore-unfixed` only with the user's approval. Never lower the threshold or remove a gate to make a pipeline pass.
- Suppressions only with a reason and expiry (`.trivyignore` / checkov skip comment with justification).
- Scan and sign the exact image you deploy: the rc (`api:1.5.0-rc.1`). The final `api:1.5.0` is the same image retagged (same digest), so scan results and cosign signatures still apply.
- Sign and verify by digest (`image@sha256:...`), never by tag. Keyless verification must pin the signer: `cosign verify --certificate-identity ... --certificate-oidc-issuer ...`.
- Upload results as SARIF to the code-scanning UI when the platform supports it.
- Secrets found in history: rotate the secret first, then clean history. Rewriting history alone is not a fix.
- CI tokens least privilege; third-party CI steps pinned (see `github-actions` / `gitlab-ci` / `azure-pipelines`).
- Scanners run with your secrets too: pin them by commit SHA or image digest. Trivy was compromised in March 2026 (binary 0.69.4, images 0.69.5 and 0.69.6, `trivy-action`/`setup-trivy` tags): never use those, see [GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23).

## Verify
- Each gate exits non-zero on a throwaway finding (never a real secret; do not commit it).
- CI secret scan has full history (GitHub `fetch-depth: 0`).
- SARIF upload runs even when the scan fails (`if: always()`) with `security-events: write`.
- After fixes, rerun the scan and report before/after counts.

## Review checklist
Public buckets/storage · `0.0.0.0/0` on admin ports · unencrypted storage/DB · wildcard IAM · privileged/root containers · `hostPath`/`hostNetwork` · missing NetworkPolicy · secrets in env files/images/state · disabled TLS verification.
