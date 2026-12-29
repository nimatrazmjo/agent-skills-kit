---
name: azure
description: Azure best practices aligned with the Well-Architected Framework and Cloud Adoption Framework — management groups/subscriptions/landing zones, naming and tagging, Entra ID RBAC least privilege, managed identities and workload identity federation, Key Vault, private endpoints, AKS/App Service/Container Apps/Functions choices, Azure Policy, monitoring and cost. Use when designing, writing IaC for, or reviewing Azure infrastructure or az CLI usage.
---

# Azure

IaC via `terraform`/`opentofu` (azurerm/azapi) or Bicep if the project uses it. Read-only `az` calls fine; mutating calls need approval (`devops-core`). Confirm first: `az account show` (tenant + subscription).
Secret reads (`az keyvault secret show`, `... keys list`, `list-connection-strings`, app settings, `acr credential show`, `account get-access-token`) put plaintext in context: ask first.

## Organization
- Management groups -> subscriptions per environment/workload (landing zones). Azure Policy at management-group level for guardrails (allowed regions, required tags, deny public IPs where needed).
- Resource groups by lifecycle (resources deployed/deleted together).
- Follow existing naming and layout: renaming usually forces replacement. For new resources only, default to CAF abbreviations: `<type>-<workload>-<env>-<region>-<nnn>` (e.g. `kv-orders-prod-weu-001`). Check each resource's limits: storage accounts 3-24 lowercase letters/digits, no hyphens (`stordersprodweu001`); Key Vault max 24; Windows VM names max 15. Tags: `env`, `owner`, `workload`, `costCenter`, `managedBy`.

## Identity
- **Managed identities** for workloads (user-assigned for shared/pre-created); no client secrets in apps.
- CI/CD: workload identity federation (GitHub OIDC / Azure DevOps service connections) — no SP secrets. Deploy identities: federated subject = one environment or branch, never `pull_request`.
- RBAC: built-in least-privilege roles at the smallest scope (resource > RG > subscription). No Owner/Contributor for CI on a whole subscription unless justified. User Access Administrator / Role Based Access Control Administrator only with role-assignment conditions. PIM for humans.

## Secrets and data
- Key Vault with RBAC authorization, soft-delete + purge protection; apps read via managed identity / Key Vault references. Management API versions before 2026-02-01 retire 2027-02-27: update old IaC; newer ones default to RBAC.
- Storage: disable shared key access where possible (azurerm then needs `storage_use_azuread = true` + data-plane RBAC for the deployer), no anonymous blob access, TLS 1.2+, private endpoints for prod.
- SQL/Postgres: Entra-only auth, private access, zone redundancy for prod, backups/geo-redundancy per RPO.

## Network
- Hub-spoke or Virtual WAN; private endpoints + private DNS zones for PaaS; NSGs least open; Azure Firewall/App Gateway WAF at the edge. No public RDP/SSH (Bastion).
- Outbound is explicit: new VNets (API after 2026-03-31) default to private subnets; add NAT Gateway (or firewall egress). azurerm `azurerm_subnet` still defaults `default_outbound_access_enabled = true`: set `false` explicitly.
- AKS: Entra ID auth with local accounts disabled, workload identity, private or IP-restricted API server; never `get-credentials --admin`.

## Compute choice (default order)
Functions (event; Flex Consumption plan, Linux Consumption is retiring) -> Container Apps (containers, simple) -> App Service (web apps) -> AKS (needs Kubernetes) -> VMs.

## Ops
- Diagnostic settings to Log Analytics; Application Insights (OpenTelemetry-based) for apps (see `observability`).
- Defender for Cloud on; Budgets and cost alerts.

## Verify
- Bicep: `az bicep build` + `az bicep lint`, then `az deployment <group|sub|mg|tenant> what-if`. Terraform: `validate` + `plan`.
- Show the diff (what-if is read-only) before asking to deploy; call out deletes and replacements.

## Do not
Secrets in app settings plain text · SP secrets in CI · Owner role for pipelines · public storage/DB for prod · resources without tags · manual portal changes to IaC-managed resources.
