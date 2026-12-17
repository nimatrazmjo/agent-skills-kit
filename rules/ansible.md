---
name: ansible
stack: ansible
scope: evidence
globs: **/*.yml, **/*.yaml, **/*.j2, **/ansible.cfg
description: Ansible hard rules.
---

# Ansible rules
Details: load skills `ansible` + `devops-core`.

MUST
- FQCN modules (`ansible.builtin.copy`); every task named; idempotent modules over `shell`/`command`.
- `command`/`shell` only with `creates`/`removes`/`changed_when`; handlers for restarts; `become` only where needed.
- Role variables prefixed with role name; inventories per environment; collections pinned in `requirements.yml`.
- Secrets via Ansible Vault or secret lookup; `no_log: true` on secret tasks.
- Validate: `ansible-lint`, `--syntax-check`, `--check --diff`, Molecule for roles.

NEVER
- `ansible-playbook` without `--check` against real hosts without user approval.
- `ignore_errors: true` to hide failures; plain-text secrets; `yes/no` booleans.
