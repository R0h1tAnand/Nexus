# Lab Setup

The platform (engine, graph, detect, report, dashboard) runs fully on
bundled fixtures with **no lab at all** — see the [README quickstart](../README.md#quickstart-fixtures-only--no-lab-required).
This document is only for standing up the real, disposable, intentionally
vulnerable Active Directory lab the IaC in `infra/` provisions.

> ⚠️ Read [SECURITY.md](../SECURITY.md) first. This lab is intentionally
> exploitable. Never expose it to the internet or reuse its credentials.

## Choosing a profile

| Profile | Hosts | Approx. RAM | Use for |
|---|---|---|---|
| `light` (default) | DC01, WS01, FS01, LNX01 | ~7GB | Fits a 16–32GB host; the `assumed_breach` and `adcs_esc` scenarios run fully on it. |
| `full` | light + WS02, DC02 (child domain) | ~11GB | Cross-domain trust-abuse scenarios, more lateral-movement targets. |

## Option A — Local (Vagrant)

Requirements: VirtualBox (or libvirt), Vagrant, Ansible 2.15+, the
`ansible.windows`/`microsoft.ad`/`community.windows` collections.

```bash
ansible-galaxy collection install -r infra/ansible/requirements.yml
cd infra/vagrant
NEXUS_LAB_PROFILE=light vagrant up
```

This brings up the VMs and then runs `infra/ansible/site.yml` against
`infra/ansible/inventory/light.ini` automatically (see the `Vagrantfile`'s
`after :up` trigger).

Snapshot/restore for fast scenario resets:

```bash
vagrant snapshot save pre-campaign
vagrant snapshot restore pre-campaign
```

Or via the CLI: `nexus lab snapshot --name pre-campaign` / `nexus lab restore --name pre-campaign`.

## Option B — Cloud (Terraform on Azure)

Requirements: an Azure subscription, Terraform >= 1.6, the Azure CLI
logged in (`az login`).

```bash
cd infra/terraform/azure
cp terraform.tfvars.example terraform.tfvars   # fill in admin_password; this file is gitignored
terraform init
terraform apply
```

Lab VMs get **no public IP** — connect only via the provisioned Azure
Bastion (`terraform output bastion_connect_command`). Update
`infra/ansible/inventory/<profile>.ini`'s `ansible_host` values with
`terraform output lab_host_private_ips`, then run:

```bash
cd infra/ansible
ansible-playbook -i inventory/light.ini site.yml
```

Tear down completely with `terraform destroy` when done — this lab costs
money while it exists and is not meant to run continuously.

## What gets provisioned

See `infra/ansible/roles/vuln-ad-config/tasks/main.yml` for the exact,
named list of intentional misconfigurations (Kerberoastable SPN, AS-REP
roastable account, a GenericAll-on-domain nested-group ACL, unconstrained
delegation, an RBCD target, a GPP artifact, an over-privileged service
account) and `roles/adcs/tasks/main.yml` for the ESC1 certificate template.
Every one of these maps to a scenario step in `src/nexus/engine/scenarios/`
and a Sigma rule in `fixtures/sigma_rules/` — see
[ATTACK_COVERAGE.md](ATTACK_COVERAGE.md).

## Pointing NEXUS at your live lab

```yaml
# nexus.yml
engine:
  default_executor: caldera
  caldera:
    url: http://<caldera-host>:8888
detect:
  default_siem: wazuh
  wazuh:
    api_url: https://<wazuh-host>:55000
graph:
  use_fixture: false
  neo4j:
    uri: bolt://<neo4j-host>:7687
lab:
  default_provider: vagrant   # or terraform
  default_profile: light
```

Then `nexus campaign run --scenario assumed_breach --live`,
`nexus graph analyze --live`, and `nexus detect validate --live` drive the
real lab instead of fixtures.
