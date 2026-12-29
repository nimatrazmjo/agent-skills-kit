# Ansible folder structure

```
ansible/
  ansible.cfg                         # [defaults] roles_path = ./roles
  inventories/
    dev/   hosts.yml  group_vars/{all.yml,web.yml}  host_vars/
    prod/  hosts.yml  group_vars/  host_vars/
  playbooks/
    site.yml                          # imports the others
    web.yml  db.yml
    group_vars/                       # only if shared across inventories
  roles/
    <role>/
      defaults/main.yml  vars/main.yml  tasks/main.yml  handlers/main.yml
      templates/  files/  meta/main.yml  README.md
      molecule/default/{molecule.yml,converge.yml,verify.yml}
  collections/requirements.yml
```
- `roles_path` is required: from `playbooks/`, Ansible does not search `../roles` by itself.
- `group_vars/` load only next to the inventory or the playbook. Playbook `group_vars/` override inventory `group_vars/`, so never put per-env values there.
- Roles are the unit of reuse; playbooks only map hosts to roles.
- Split large `tasks/main.yml` into `tasks/<topic>.yml` + `import_tasks`.
- Vault-encrypted files named `vault.yml` next to the vars they belong to.
