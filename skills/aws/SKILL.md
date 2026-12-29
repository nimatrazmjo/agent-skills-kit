---
name: aws
description: AWS best practices aligned with the Well-Architected Framework — multi-account with Organizations/SCPs, IAM least privilege and roles (no long-lived keys), OIDC for CI, VPC design, encryption with KMS, S3 safety, managed services (ECS/EKS/Lambda/RDS), tagging, logging (CloudTrail/CloudWatch), cost control. Use when designing, writing IaC for, or reviewing AWS infrastructure or AWS CLI/SDK usage.
---

# AWS

IaC via `terraform`/`opentofu` (or CDK/CloudFormation if the project uses them). Read-only `aws` CLI calls are fine; mutating calls need approval (`devops-core`). Always confirm account + region first: `aws sts get-caller-identity`, `aws configure list` (profile/region, overridden by env vars). Scripted calls: `--no-cli-pager`.
Secret reads (`secretsmanager get-secret-value`, `ssm get-parameter(s) --with-decryption`, `sts assume-role`, `ecr get-login-password`, Lambda and ECS task definitions with environment variables) put plaintext in context: ask first.

## Accounts and identity
- Separate accounts per environment (and for security/logging) under AWS Organizations; guardrails with SCPs (principals) and RCPs (resources, data perimeter); centralized root access for member accounts; IAM Identity Center for humans.
- Workloads use **IAM roles** (instance profile, ECS task role, EKS Pod Identity / IRSA, Lambda role). No IAM user access keys.
- CI: GitHub/GitLab/Azure OIDC provider -> role with trust conditions on `aud` and `sub` (repo + branch/environment). GitHub repos created, renamed or transferred after 2026-07-15 use `repo:OWNER@OWNER-ID/REPO@REPO-ID:...`: check the repo's actual `sub` format.
- Policies: specific actions + resource ARNs; conditions (`aws:SourceVpce`, tags). Use IAM Access Analyzer to refine. No `"Action": "*"`.
- `iam:PassRole`: named role ARNs + `iam:PassedToService`. Pipelines that create roles: require a permissions boundary.
- Trust policies: no wildcard OIDC `sub`. Confused deputy: `sts:ExternalId` for third-party cross-account; `aws:SourceArn` / `aws:SourceAccount` for service principals.
- `AccessDenied`: add the exact missing action on the exact resource; never broaden to `*` or an admin policy.

## Network
- VPC across >= 2 AZs (3 for prod): public subnets only for load balancers/NAT; workloads and data in private subnets.
- Security groups reference other SGs, not wide CIDRs; no `0.0.0.0/0` on admin/DB ports. SSM Session Manager instead of SSH/bastions.
- VPC endpoints (S3, ECR, Secrets Manager...) for private traffic and NAT cost.
- EC2: require IMDSv2 (`metadata_options { http_tokens = "required" }` + account-level default, per region): IMDSv1 lets SSRF steal role credentials.

## Data
- Encryption at rest everywhere (KMS CMK for sensitive data; EBS encryption by default on, per region), TLS in transit.
- S3: Block Public Access on (account + bucket), `BucketOwnerEnforced`, versioning for important data, lifecycle rules, bucket policies deny non-TLS.
- RDS/Aurora: private, Multi-AZ for prod, automated backups + deletion protection, RDS-managed master password in Secrets Manager (rotated).

## Compute choice (default order)
Lambda (event/short) -> ECS Fargate (containers, simple) -> EKS (needs Kubernetes ecosystem) -> EC2 (special needs).

## SDK usage
- Default credential chain (no keys in code or config); create clients once and reuse them (in Lambda, outside the handler).
- Paginators for list calls; explicit timeouts and retry mode (`standard`/`adaptive`).
- Lambda/SQS handlers idempotent (delivery is at-least-once); DLQ on queues and async invokes; report partial batch failures.

## Ops
- CloudTrail (org trail) + Config + GuardDuty + Security Hub CSPM on in all accounts.
- CloudWatch logs with retention set; alarms on SLO signals (see `observability`).
- Tags: `Environment`, `Owner`, `Application`, `CostCenter`, `ManagedBy` via provider `default_tags`; Budgets + cost anomaly detection.
- Cost traps: NAT gateway data, cross-AZ traffic, public IPv4, EKS extended-support versions. Consider Graviton and Savings Plans.

## Verify
- `terraform validate` + `plan` (or `cdk diff`); IaC security scan (`trivy config` / `checkov`, see `devsecops`).
- New or changed IAM policy: `aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document file://policy.json` (`RESOURCE_POLICY` for trust/bucket policies).
- Report replacements/destroys, public exposure and new cost-bearing resources.

## Do not
Root account use · IAM user keys in CI/apps · public S3/RDS · `0.0.0.0/0` SSH · `*` IAM policies · unencrypted storage · single-AZ prod · resources created by hand in console.
