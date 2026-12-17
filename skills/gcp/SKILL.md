---
name: gcp
description: Google Cloud best practices aligned with the Google Cloud Architecture Framework — resource hierarchy (org/folders/projects), IAM least privilege with service accounts and no keys, Workload Identity Federation for CI, Workload Identity for GKE, VPC and Private Service Connect, Secret Manager, Cloud Run/GKE/Cloud Functions choices, org policies, logging, labels and cost. Use when designing, writing IaC for, or reviewing GCP infrastructure or gcloud usage.
---

# Google Cloud

IaC via `terraform`/`opentofu` (google provider; Cloud Foundation Fabric / terraform-google-modules if used). Read-only `gcloud` fine; mutating calls need approval (`devops-core`). Confirm first: `gcloud config list` (account + project).

## Hierarchy
- Organization -> folders (env or business unit) -> projects per workload+environment. Org policies for guardrails (e.g. disable SA key creation, restrict regions, no external IPs on VMs, uniform bucket access).
- Labels: `env`, `owner`, `app`, `cost-center`; billing budgets + alerts per project.

## Identity
- One service account per workload, minimal predefined roles (custom roles if needed) at project/resource level. Avoid basic roles (Owner/Editor/Viewer).
- **No service account keys**: GKE Workload Identity Federation for pods, attached SA for Cloud Run/Functions/VMs, Workload Identity Federation for GitHub/GitLab/Azure DevOps CI.
- Groups for humans; IAM Recommender to remove excess permissions.

## Network and data
- Custom-mode VPC (or Shared VPC from a host project); private Google access; Private Service Connect / private IP for Cloud SQL; Cloud NAT for egress; firewall rules by service account/tags, no `0.0.0.0/0` on admin ports (IAP TCP forwarding instead of SSH open).
- Secret Manager for secrets; CMEK for sensitive data if required.
- Cloud Storage: uniform bucket-level access, public access prevention enforced, versioning/retention as needed.

## Compute choice (default order)
Cloud Run (containers, default) -> Cloud Run functions (events) -> GKE Autopilot (needs Kubernetes) -> GKE Standard / Compute Engine (special needs).

## Ops
- Cloud Audit Logs (Data Access where needed), log sinks to central project; Cloud Monitoring SLOs (see `observability`); Security Command Center.

## Do not
SA key files · basic roles · default compute SA with Editor for workloads · public buckets · open firewall to the internet for SSH/RDP · resources without labels · console changes to IaC resources.
