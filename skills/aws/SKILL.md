---
name: aws
description: AWS best practices aligned with the Well-Architected Framework — multi-account with Organizations/SCPs, IAM least privilege and roles (no long-lived keys), OIDC for CI, VPC design, encryption with KMS, S3 safety, managed services (ECS/EKS/Lambda/RDS), tagging, logging (CloudTrail/CloudWatch), cost control. Use when designing, writing IaC for, or reviewing AWS infrastructure or AWS CLI/SDK usage.
---

# AWS

IaC via `terraform`/`opentofu` (or CDK/CloudFormation if the project uses them). Read-only `aws` CLI calls are fine; mutating calls need approval (`devops-core`). Always confirm account + region first: `aws sts get-caller-identity`, `AWS_REGION`.
Secret reads (`secretsmanager get-secret-value`, `ssm get-parameter(s) --with-decryption`, `sts assume-role`, `ecr get-login-password`, Lambda and ECS task definitions with environment variables) put plaintext in context: ask first.

## Accounts and identity
- Separate accounts per environment (and for security/logging) under AWS Organizations; guardrails with SCPs (principals) and RCPs (resources, data perimeter); centralized root access for member accounts; IAM Identity Center for humans.
- Workloads use **IAM roles** (instance profile, ECS task role, EKS Pod Identity / IRSA, Lambda role). No IAM user access keys.
- CI: GitHub/GitLab/Azure OIDC provider -> role with trust conditions on `aud` and `sub` (repo + branch/environment). GitHub repos created, renamed or transferred after 2026-07-15 use `repo:OWNER@OWNER-ID/REPO@REPO-ID:...`: check the repo's actual `sub` format.
- Policies: specific actions + resource ARNs; conditions (`aws:SourceVpce`, tags). Use IAM Access Analyzer to refine. No `"Action": "*"`.

## Network
- VPC across >= 2 AZs (3 for prod): public subnets only for load balancers/NAT; workloads and data in private subnets.
- Security groups reference other SGs, not wide CIDRs; no `0.0.0.0/0` on admin/DB ports. SSM Session Manager instead of SSH/bastions.
- VPC endpoints (S3, ECR, Secrets Manager...) for private traffic and NAT cost.

## Data
- Encryption at rest everywhere (KMS CMK for sensitive data), TLS in transit.
- S3: Block Public Access on (account + bucket), `BucketOwnerEnforced`, versioning for important data, lifecycle rules, bucket policies deny non-TLS.
- RDS/Aurora: private, Multi-AZ for prod, automated backups + deletion protection, RDS-managed master password in Secrets Manager (rotated).

## Compute choice (default order)
Lambda (event/short) -> ECS Fargate (containers, simple) -> EKS (needs Kubernetes ecosystem) -> EC2 (special needs).

## Ops
- CloudTrail (org trail) + Config + GuardDuty + Security Hub CSPM on in all accounts.
- CloudWatch logs with retention set; alarms on SLO signals (see `observability`).
- Tags: `Environment`, `Owner`, `Application`, `CostCenter`, `ManagedBy` via provider `default_tags`; Budgets + cost anomaly detection.
- Cost traps: NAT gateway data, cross-AZ traffic, public IPv4, EKS extended-support versions. Consider Graviton and Savings Plans.

## Do not
Root account use · IAM user keys in CI/apps · public S3/RDS · `0.0.0.0/0` SSH · `*` IAM policies · unencrypted storage · single-AZ prod · resources created by hand in console.
