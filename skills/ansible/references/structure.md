# Ansible folder structure

```
ansible/
  ansible.cfg
  inventories/
    dev/   hosts.yml  group_vars/{all.yml,web.yml}  host_vars/
    prod/  hosts.yml  group_vars/  host_vars/
  playbooks/
    site.yml                          # imports the others
    web.yml  db.yml
  roles/
    <role>/
      defaults/main.yml  vars/main.yml  tasks/main.yml  handlers/main.yml
      templates/  files/  meta/main.yml  README.md
      molecule/default/{molecule.yml,converge.yml,verify.yml}
  collections/requirements.yml
  group_vars/ (only if shared across inventories)
```
- Roles are the unit of reuse; playbooks only map hosts to roles.
- Split large `tasks/main.yml` into `tasks/<topic>.yml` + `import_tasks`.
- Vault-encrypted files named `vault.yml` next to the vars they belong to.
