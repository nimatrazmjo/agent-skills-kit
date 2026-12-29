---
name: ansible
description: Ansible best practices — inventory and group_vars layout, roles with defaults/tasks/handlers, FQCN modules, idempotency, check/diff mode, Ansible Vault for secrets, collections pinned in requirements.yml, ansible-lint and Molecule testing. Use when writing, changing, or reviewing Ansible playbooks, roles, or inventories.
---

# Ansible

Folder layout and dependency rules: read `references/structure.md`.

## Layout
- Inventory per environment; never mix prod and dev in one inventory.
- Variables: role `defaults/` (overridable) < `group_vars` < `host_vars` < role `vars/` (constants). Prefix role variables with the role name (`nginx_port`).

## Version
Run `ansible --version` and `ansible-galaxy collection list` first. Confirm module parameters with `ansible-doc <fqcn>`. Pin `version:` for each collection in `collections/requirements.yml`.
- core 2.19+: conditionals (`when:`, `that:`) must evaluate to a real boolean (`when: items | length > 0`, not `when: items`).
- core 2.20+: injected fact variables are deprecated (off by default from 2.24): use `ansible_facts['os_family']`, not `ansible_os_family`.

## Tasks
- Fully Qualified Collection Names: `ansible.builtin.copy`, `community.general.ufw`.
- Every task has a `name:` (imperative, unique).
- **Idempotent**: use modules, not `shell`/`command`. If `command` is unavoidable: `creates:`/`removes:` or `changed_when:`/`failed_when:`.
- Handlers for restarts (`notify:`), not unconditional restarts.
- `become: true` only on tasks/plays that need it.
- `ansible.builtin.template` with `{{ ansible_managed | comment }}` header; `validate:` for config files (e.g. `visudo -cf %s`; `nginx -t -c %s` works only for the main `nginx.conf`, not site snippets).
- Loops with `loop:`; `block`/`rescue` for error handling.
- YAML booleans `true/false`; no `yes/no`.

## Secrets
- `ansible-vault view/decrypt` and `ansible-inventory --list/--host` print decrypted secrets: ask first.
- Ansible Vault (`ansible-vault encrypt_string`) or lookup from secret manager/Vault. `no_log: true` on tasks handling secrets.
- Vault password from a file/script outside the repo or CI secret.
- Never disable SSH host checking (`host_key_checking = False`, `ANSIBLE_HOST_KEY_CHECKING=False`, `StrictHostKeyChecking=no`).
- Unavoidable `shell` with variables: `{{ var | quote }}`.

## Test and validate
Run from the folder holding `ansible.cfg` (e.g. `ansible/`): it loads from the current directory.
```
ansible-galaxy collection install -r collections/requirements.yml   # pinned deps first
ansible-lint
ansible-playbook playbooks/site.yml --syntax-check
ansible-playbook -i inventories/dev playbooks/site.yml --check --diff
molecule test      # per role, if set up; creates, changes and destroys test instances
```
- `--check` is not a guarantee: tasks with `check_mode: false` still change hosts; grep for it first. `--diff` can print secrets (`diff: false` / `no_log: true` on those tasks).
- Fix lint findings; don't add `noqa` or `skip_list` entries to pass.
- Done = idempotent: Molecule's idempotence step, or a second approved dev run with `changed=0`. `--check` can't prove it and skips most `command`/`shell` tasks. Report the PLAY RECAP, and every check skipped (unreachable hosts, missing vault password).
- `molecule test`: fine with local containers; ask first if the driver creates cloud resources.
Real run (without `--check`, including ad-hoc `ansible -m` and `ansible-pull`): only with approval (see `devops-core`); start with `--limit` on one host / dev.

## Do not
Short module names · `shell` where a module exists · secrets in plain vars · `ignore_errors: true` to hide failures · non-idempotent tasks · unpinned collections · running against prod inventory without `--check` first.
