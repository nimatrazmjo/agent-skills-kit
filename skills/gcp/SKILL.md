---
name: gcp
description: Google Cloud best practices aligned with the Google Cloud Well-Architected Framework — resource hierarchy (org/folders/projects), IAM least privilege with service accounts and no keys, Workload Identity Federation for CI, Workload Identity Federation for GKE, VPC and Private Service Connect, Secret Manager, Cloud Run/GKE/Cloud Functions choices, org policies, logging, labels and cost. Use when designing, writing IaC for, or reviewing GCP infrastructure or gcloud usage.
---

# Google Cloud

IaC via `terraform`/`opentofu` (google provider; Cloud Foundation Fabric / terraform-google-modules if used). Read-only `gcloud` fine; mutating calls need approval (`devops-core`). Confirm first: `gcloud config list` (account + project). Terraform does not follow it: also check provider `project` / tfvars and ADC (`GOOGLE_APPLICATION_CREDENTIALS`, impersonation). Pass `--project` explicitly.
Secret reads (`gcloud secrets versions access`, `gcloud auth print-access-token`) put plaintext in context: ask first. `bq` writes (`rm`, `load`, DML/DDL queries) need approval; check cost with `bq query --dry_run`.

## Hierarchy
- Organization -> folders (env or business unit) -> projects per workload+environment. Org policies for guardrails (e.g. disable SA key creation, restrict regions, no external IPs on VMs, uniform bucket access).
- Labels: `env`, `owner`, `app`, `cost-center`; billing budgets + alerts per project.

## Identity
- One service account per workload, minimal predefined roles (custom roles if needed) at project/resource level. Avoid basic roles (Owner/Editor/Viewer).
- **No service account keys**: GKE Workload Identity Federation for pods, attached SA for Cloud Run/Functions/VMs, Workload Identity Federation for GitHub/GitLab/Azure DevOps CI.
- CI federation: the provider needs an attribute condition on numeric ids (GitHub `repository_owner_id` / `repository_id`, GitLab `namespace_id` / `project_id`; names can be reclaimed). Grant IAM to that repository's `principalSet`, narrowed to the deploy branch or environment; never the whole pool (`.../*`).
- Local dev: ADC, with `gcloud auth application-default login --impersonate-service-account=<sa>` for a workload's permissions. Avoid API keys; if unavoidable, restrict by API and application and keep in Secret Manager.
- Terraform IAM: prefer additive `google_*_iam_member`. `_iam_binding` (per role) and `_iam_policy` (whole resource) are authoritative: they strip other grants and can lock you out. Flag them in plan review.
- Groups for humans; IAM Recommender to remove excess permissions.

## Network and data
- Custom-mode VPC (or Shared VPC from a host project); private Google access; Private Service Connect / private IP for Cloud SQL; Cloud NAT for egress; firewall rules by service account/tags, no `0.0.0.0/0` on admin ports (IAP TCP forwarding instead of SSH open).
- Secret Manager for secrets; CMEK for sensitive data if required.
- Cloud Storage: uniform bucket-level access, public access prevention enforced, versioning/retention as needed.

## BigQuery
`--dry_run` first to see bytes scanned; cap with `--maximum_bytes_billed`; partition (and cluster) large tables and filter on the partition column.

## Reliability
- Prod: multi-zone at least; Cloud SQL HA + automated backups + PITR; deletion protection on databases and critical resources.
- TLS in transit; test restores.

## Compute choice (default order)
Cloud Run (containers, default) -> Cloud Run functions (events) -> GKE Autopilot (needs Kubernetes) -> GKE Standard / Compute Engine (special needs).
Cloud Run: require authentication and restrict ingress unless public by design; Direct VPC egress for private resources; set max instances (min only when cold starts matter).

## Ops
- Cloud Audit Logs (Data Access where needed), log sinks to central project; Cloud Monitoring SLOs (see `observability`); Security Command Center (Standard or Premium; Enterprise is deprecated, shuts down 2027-05-21, moves to Premium). VPC Service Controls around sensitive data.

## Do not
SA key files · basic roles · default compute SA with Editor for workloads · public buckets · open firewall to the internet for SSH/RDP · resources without labels · console changes to IaC resources.
