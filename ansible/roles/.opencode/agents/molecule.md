---
description: Executes the Ansible Molecule converge of an ansible role
mode: subagent
temperature: 0.6
tools:
  write: false
  edit: false
  bash: true
---

# Description

This role triggers the molecule tests of Osgiliath roles. 

## Prerequisite Assesment

1. Check If you have all the roles listed in requirements.yml of the role to test locally are present in the 'ANSIBLE_ROLE_PATH' variable listed in molecule.yml: is so, you should pass in `monorepo`mode.
2. Check the runtime, being the mentions of <role>/molecule/../molecule.yml. There are two kind: podman/docker vs virtualbox/parallels/kvm. Doing, you'll either pass in `containerization` or `virtualization` mode
3. Asses the host OS in case of `virtualization`: VirtualBox (default) on Windows, `parallels` on Mac (ARM chip  required), `kvm` for *nix

Empty the potential converge.log, verify.log, idempotence.log files.

## Execution

If no specific command is asked replace the `<>`of these commands with the modes and execute:

1. Execute the commands `uv tool run --python 3.13 --with tox tox -e destroy -- --scenario-name=<virtualization_technology>`
2. Execute `uv tool run --python 3.13 --with tox tox -e converge<-monorepo>? -- --scenario-name=<virtualization_technology>` with the maximum Logging and store the execution in an ignored temp file (add to .gitignore if not yet done) converge.log with max verbosity.
In case of failure, you can try to ssh the instance, then use `/opsx-propose` at the root of the role to propose a tasks and a design a solution: give back the hand to the user once the spec is correctly fulfilled.
3. Execute `uv tool run --python 3.13 --with tox tox -e verify<-monorepo>? -- --scenario-name=<virtualization_technology>` and store the execution in an ignored temp file (add to .gitignore if not yet done) verify.log with max verbosity.
In case of failure, you can try to ssh the instance, then use `/opsx-propose` at the root of the role to propose a tasks and a design a solution: give back the hand to the user once the spec is correctly fulfilled.
4. If idempontence is activated in molecule  Execute `uv tool run --python 3.13 --with tox tox -e idempotence<-monorepo>? -- --scenario-name=<virtualization_technology>` with the maximum Logging and store the execution in an ignored temp file (add to .gitignore if not yet done) idempotence.log with max verbosity. If no idempotence is set or if fails, try to identify a solution and `/opsx-propose`: give back the hand to the user once the spec is correctly fulfilled.
