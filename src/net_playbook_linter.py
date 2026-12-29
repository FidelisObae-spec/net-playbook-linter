#!/usr/bin/env python3
"""Lint Ansible playbooks for common automation hygiene problems.

Offline static checks only: parses YAML, never runs a playbook and
never connects to a host. Every sample playbook in ``samples/`` is
synthetic and labelled as such.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    raise SystemExit("PyYAML is required: pip install -r requirements.txt")

META_KEYS = {
    "name", "when", "become", "become_user", "vars", "register", "notify",
    "args", "loop", "with_items", "with_dict", "ignore_errors", "changed_when",
    "failed_when", "tags", "loop_control", "environment", "delegate_to",
    "connection", "remote_user", "gather_facts", "check_mode", "block",
    "rescue", "always", "hosts", "tasks", "handlers", "pre_tasks", "post_tasks",
    "roles", "collections", "vars_files", "force_handlers", "serial",
}


@dataclass
class Finding:
    severity: str  # error | warning
    rule: str
    location: str
    message: str


def _module_keys(task: dict) -> list[str]:
    keys = []
    for key in task:
        short = str(key).rsplit(".", 1)[-1]
        if short not in META_KEYS:
            keys.append(short)
    return keys


def lint_task(task: object, location: str) -> list[Finding]:
    findings: list[Finding] = []
    if not isinstance(task, dict):
        return [Finding("error", "task-not-mapping", location, "task is not a mapping")]
    label = str(task.get("name", "<unnamed>"))
    loc = f"{location} :: {label}"
    if "name" not in task:
        findings.append(Finding("warning", "task-missing-name", location, "task has no name; named tasks make --step and logs readable"))
    modules = _module_keys(task)
    if not modules:
        findings.append(Finding("error", "task-missing-module", loc, "no module found in task"))
        return findings
    for module in modules:
        value = task.get(module)
        if module in ("shell", "command"):
            findings.append(Finding(
                "warning", "prefer-module-over-shell", loc,
                f"uses '{module}'; prefer a dedicated module so the task is idempotent and checkable (or add changed_when/creates)"))
            args = value if isinstance(value, dict) else {}
            mod_args = task.get("args") if isinstance(task.get("args"), dict) else {}
            if not (args.get("creates") or args.get("removes") or mod_args.get("creates") or mod_args.get("removes") or "changed_when" in task):
                findings.append(Finding(
                    "warning", "shell-without-guard", loc,
                    f"'{module}' task has no creates/removes guard or changed_when"))
        if module == "debug" and isinstance(value, dict) and "var" not in value and "msg" not in value:
            findings.append(Finding("warning", "debug-without-output", loc, "debug task sets neither var nor msg"))
    return findings


def lint_playbook(path: Path) -> list[Finding]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [Finding("error", "invalid-yaml", str(path), str(exc))]
    if not isinstance(data, list) or not data:
        return [Finding("error", "not-a-playbook", str(path), "expected a list of plays")]
    findings: list[Finding] = []
    for i, play in enumerate(data):
        loc = f"{path} play[{i}]"
        if not isinstance(play, dict):
            findings.append(Finding("error", "play-not-mapping", loc, "play is not a mapping"))
            continue
        if "hosts" not in play:
            findings.append(Finding("error", "play-missing-hosts", loc, "play has no 'hosts:'"))
        tasks = play.get("tasks")
        if tasks is None:
            findings.append(Finding("warning", "play-missing-tasks", loc, "play has no tasks"))
            continue
        if not isinstance(tasks, list):
            findings.append(Finding("error", "tasks-not-list", loc, "'tasks:' is not a list"))
            continue
        for j, task in enumerate(tasks):
            findings.extend(lint_task(task, f"{loc} task[{j}]"))
        for section in ("handlers", "pre_tasks", "post_tasks"):
            items = play.get(section)
            if isinstance(items, list):
                for j, task in enumerate(items):
                    findings.extend(lint_task(task, f"{loc} {section}[{j}]"))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lint Ansible playbooks (offline static checks).")
    parser.add_argument("playbooks", nargs="+", help="Playbook .yml/.yaml files")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on warnings too")
    args = parser.parse_args(argv)

    errors = warnings = 0
    for name in args.playbooks:
        path = Path(name)
        if not path.is_file():
            print(f"error   file-not-found {path}")
            errors += 1
            continue
        for f in lint_playbook(path):
            print(f"{f.severity:8} {f.rule:26} {f.location} :: {f.message}")
            if f.severity == "error":
                errors += 1
            else:
                warnings += 1
    print(f"\n{errors} error(s), {warnings} warning(s)")
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
