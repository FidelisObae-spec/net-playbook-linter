# net-playbook-linter

**Static linter for Ansible playbooks — Python + YAML/Ansible**

Catches the small hygiene problems that make playbooks hard to review and unsafe to re-run — before Ansible ever executes anything. Offline and read-only: it parses YAML and reports findings, it never runs a playbook or connects to a host.

Rules:

| Rule | Severity | What it catches |
| --- | --- | --- |
| `invalid-yaml` | error | playbook does not parse |
| `not-a-playbook` / `play-missing-hosts` | error | structure is not a runnable play list |
| `task-missing-module` | error | a task has no module key |
| `task-missing-name` | warning | unnamed tasks (logs and `--step` become guesswork) |
| `prefer-module-over-shell` | warning | `shell:`/`command:` where a dedicated module would be idempotent |
| `shell-without-guard` | warning | shell/command with no `creates`/`removes`/`changed_when` |
| `debug-without-output` | warning | `debug:` task that prints neither `var` nor `msg` |

> **Sample data:** playbooks in `samples/` are **synthetic** — invented hosts and tasks for this repo. `good.yml` should lint clean; `messy.yml` is deliberately messy.

## Run

```bash
pip install -r requirements.txt
python3 src/net_playbook_linter.py samples/good.yml samples/messy.yml
python3 src/net_playbook_linter.py --strict samples/messy.yml   # warnings fail too
```

Exit code is `1` on errors (or on warnings with `--strict`), otherwise `0` — ready for CI or a pre-commit check.

## Test

```bash
pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

## Limitations

- Style/hygiene rules only — it does not replace `ansible-lint`, syntax-check, or a real `ansible-playbook --syntax-check` against your inventory.
- It lint-checks `tasks`, `handlers`, `pre_tasks` and `post_tasks`; roles need their own files linted.

## License

MIT — see `LICENSE`.
