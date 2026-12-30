# Contributing to NEXUS

Thanks for taking a look. NEXUS is a portfolio/study project, but it's built
to be extended like a real one — new scenarios, executors, detection
content, and infra are all meant to be added by following the patterns
already in the codebase, not by special-casing them.

## Before you start

Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the module map and
[SECURITY.md](SECURITY.md) for the safety ground rules — this project
intentionally builds vulnerable infrastructure and offensive tooling; every
contribution needs to keep that lab-only, authorized-use-only framing
intact.

## Local setup

```bash
git clone <repo-url> && cd nexus
python -m venv .venv && source .venv/bin/activate
make install          # pip install -e ".[all]"
make check            # lint + typecheck + test — should be green on a clean checkout
make demo             # proves the fixture-backed pipeline works end-to-end
```

For the web dashboard:

```bash
make web-install
make web-dev          # http://localhost:3000, demo mode, no backend needed
```

See `make help` for the full task list.

## Where things live

| You want to... | Start here |
|---|---|
| Add an ATT&CK-mapped campaign step | [docs/SCENARIO_AUTHORING.md](docs/SCENARIO_AUTHORING.md) |
| Add/tune a Sigma rule or detection fixture | [docs/DETECTION_AUTHORING.md](docs/DETECTION_AUTHORING.md) |
| Add a new C2/emulation backend | `src/nexus/engine/executors/` — subclass `Executor` (`base.py`), register it in `executors/registry.py` |
| Add a BloodHound/graph query or path heuristic | `src/nexus/graph/queries.py`, `graph/pathfinder.py` |
| Add a report section or output format | `src/nexus/report/generator.py`, `report/templates/*.j2` |
| Add a FastAPI route | `src/nexus/api/app.py`, then mirror it in `web/src/lib/datasource/{live,demo}.ts` and `web/src/lib/types.ts` |
| Add a dashboard page/chart | `web/src/app/`, `web/src/components/` |
| Add/modify the vulnerable-AD lab | `infra/ansible/roles/`, `infra/vagrant/`, `infra/terraform/azure/` |

## Pull requests

1. Fork, branch off `main`, make focused changes — one concern per PR.
2. `make check` must pass locally (`ruff check`, `mypy src/nexus`, `pytest`).
   If you touched the web app, `make web-lint` and `make web-build` too.
3. If you added a scenario step, executor, Sigma rule, or report field,
   update the matching fixtures (`fixtures/`) so `nexus demo` keeps working
   offline, and add/update a test under `tests/` pinning the behavior.
4. If you changed anything the FastAPI API or CLI returns, re-run
   `python scripts/export_web_fixtures.py` and commit the refreshed
   `web/public/fixtures/*.json` so the public demo stays in sync.
5. Keep commits scoped and messages descriptive; squash noisy WIP commits
   before opening the PR.
6. CI (`.github/workflows/ci.yml`) runs backend lint/type/test, builds the
   sample report, builds the Next.js app in demo mode, and checks Ansible
   YAML/Terraform formatting — all of it should be green before review.

## Coding conventions

- Python: 3.11+, type-hinted, Pydantic v2 models for all data shapes (never
  bare dicts for anything crossing a module boundary). `ruff format` /
  `ruff check` (line length 120) and `mypy` (strict-ish, no `Any` leaks in
  public signatures) are enforced in CI — run `make format` before
  committing.
- TypeScript: the `NexusDataSource` interface (`web/src/lib/datasource/`) is
  the one place `live` vs `demo` mode diverges — a new API field needs a
  matching field in **both** `live.ts` and `demo.ts`, typed in `types.ts`.
- Ansible tasks are named `"[Weakness Category] Description"` when they
  introduce an intentional misconfiguration, so the lab's attack surface is
  self-documenting from `ansible-playbook --list-tasks`.
- New techniques need an entry in `fixtures/attack/techniques.json` if
  they're not already covered — see `attack/loader.py::get_technique()`.

## Reporting a security issue

This is a deliberately offensive/vulnerable lab project, not a service with
users to protect — most "vulnerabilities" here are the point. See
[SECURITY.md](SECURITY.md) for what is and isn't in scope for a report (e.g.
an unintended RCE in the *control plane*, not an intended misconfiguration
in the simulated lab, would be worth reporting).
