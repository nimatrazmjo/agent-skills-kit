---
name: ansible
description: Ansible best practices — inventory and group_vars layout, roles with defaults/tasks/handlers, FQCN modules, idempotency, check/diff mode, Ansible Vault for secrets, collections pinned in requirements.yml, ansible-lint and Molecule testing. Use when writing, changing, or reviewing Ansible playbooks, roles, or inventories.
---

# Ansible

## Layout
```
ansible.cfg
inventories/{dev,prod}/{hosts.yml,group_vars/,host_vars/}
playbooks/site.yml, playbooks/<purpose>.yml
roles/<role>/{defaults,vars,tasks,handlers,templates,files,meta}/main.yml
collections/requirements.yml          # pinned versions
```
- Inventory per environment; never mix prod and dev in one inventory.
- Variables: role `defaults/` (overridable) < `group_vars` < `host_vars`. Prefix role variables with the role name (`nginx_port`).

## Tasks
- Fully Qualified Collection Names: `ansible.builtin.copy`, `community.general.ufw`.
- Every task has a `name:` (imperative, unique).
- **Idempotent**: use modules, not `shell`/`command`. If `command` is unavoidable: `creates:`/`removes:` or `changed_when:`/`failed_when:`.
- Handlers for restarts (`notify:`), not unconditional restarts.
- `become: true` only on tasks/plays that need it.
- `ansible.builtin.template` with `{{ ansible_managed | comment }}` header; `validate:` for config files (e.g. `nginx -t -c %s`).
- Loops with `loop:`; `block`/`rescue` for error handling.
- YAML booleans `true/false`; no `yes/no`.

## Secrets
- Ansible Vault (`ansible-vault encrypt_string`) or lookup from secret manager/Vault. `no_log: true` on tasks handling secrets.
- Vault password from a file/script outside the repo or CI secret.

## Test and validate (read-only)
```
ansible-lint
ansible-playbook playbooks/site.yml --syntax-check
ansible-playbook -i inventories/dev playbooks/site.yml --check --diff
molecule test      # per role, if Molecule is set up
```
Real run (without `--check`): only with approval (see `devops-core`); start with `--limit` on one host / dev.

## Do not
Short module names · `shell` where a module exists · secrets in plain vars · `ignore_errors: true` to hide failures · non-idempotent tasks · unpinned collections · running against prod inventory without `--check` first.
