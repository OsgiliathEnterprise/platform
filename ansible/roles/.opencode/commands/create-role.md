---
description: Create a new Ansible role from role-templates (vm or podman variant) — scaffold, lint gate, git init, first-converge smoke test
agent: ansible-role-create
model: inherit
---
Scaffold a new Ansible role end-to-end via the `ansible-role-create` subagent (task tool with `subagent_type: ansible-role-create`): instantiate from `role-templates`, fill TODOs, pipdep+lint gate, git init + initial commit, first-converge smoke test on the host OS scenario.

Inputs to pass in the command argument:
- Required: role name (`^[a-z][a-z0-9_]*$`), variant (`vm` or `podman`), one-line description
- Optional: namespace (default `tcharl`), groups (vm only, comma-separated), box/image overrides

Example: `/create-role dhcp_server vm "Configures a DHCP server with named zones"`
