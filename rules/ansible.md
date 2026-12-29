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
- Follow the folder layout in skill `ansible` `references/structure.md`: inventories per env, roles as the unit of reuse.
- FQCN modules (`ansible.builtin.copy`); every task named; idempotent modules over `shell`/`command`.
- `command`/`shell` only with `creates`/`removes`/`changed_when`; handlers for restarts; `become` only where needed.
- Role variables prefixed with role name; inventories per environment; collections pinned in `requirements.yml`.
- Secrets via Ansible Vault or secret lookup; `no_log: true` on secret tasks.
- Validate: `ansible-lint`, `--syntax-check`, `--check --diff` (grep for `check_mode: false` first), Molecule for roles.

NEVER
- `ansible-playbook` without `--check`, ad-hoc `ansible -m`, or `ansible-pull` against real hosts without user approval.
- `ignore_errors: true` to hide failures; plain-text secrets; `yes/no` booleans.
