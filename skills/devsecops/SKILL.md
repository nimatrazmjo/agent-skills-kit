---
name: devsecops
description: Security scanning and supply-chain controls in pipelines — secret scanning (gitleaks), dependency and image scanning (Trivy/Grype), IaC misconfiguration scanning (Checkov/Trivy config/tfsec-style rules), SAST, SBOM generation, image signing and provenance (cosign, SLSA). Use when adding security checks to CI/CD, hardening a pipeline, or reviewing infra for security.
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
| build | SBOM | `syft` or `trivy --format cyclonedx/spdx` |
| release | sign + provenance | `cosign sign` (keyless OIDC), SLSA provenance / build attestations |
| deploy | admission policy | Kyverno / OPA Gatekeeper: require signed images, non-root, limits |

## Rules
- **Gate**: fail the build on any CRITICAL or HIGH finding (vulnerabilities, IaC misconfig, secrets) — e.g. `trivy ... --severity CRITICAL,HIGH --exit-code 1`, `checkov --hard-fail-on CRITICAL,HIGH`, gitleaks any finding. Report MEDIUM/LOW without failing.
- `--ignore-unfixed` only with the user's approval. Never lower the threshold or remove a gate to make a pipeline pass.
- Suppressions only with a reason and expiry (`.trivyignore` / checkov skip comment with justification).
- Scan and sign the exact image you deploy: the rc (`api:1.5.0-rc.1`). The final `api:1.5.0` is the same image retagged (same digest), so scan results and cosign signatures still apply.
- Upload results as SARIF to the code-scanning UI when the platform supports it.
- Secrets found in history: rotate the secret first, then clean history. Rewriting history alone is not a fix.
- CI tokens least privilege; third-party CI steps pinned (see `github-actions` / `gitlab-ci` / `azure-pipelines`).

## Review checklist
Public buckets/storage · `0.0.0.0/0` on admin ports · unencrypted storage/DB · wildcard IAM · privileged/root containers · `hostPath`/`hostNetwork` · missing NetworkPolicy · secrets in env files/images/state · disabled TLS verification.
