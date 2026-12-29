import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from net_playbook_linter import lint_playbook  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def rules(findings):
    return {f.rule for f in findings}


class TestLinter(unittest.TestCase):
    def test_good_sample_is_clean(self):
        self.assertEqual(lint_playbook(ROOT / "samples" / "good.yml"), [])

    def test_messy_sample_flags_rules(self):
        found = rules(lint_playbook(ROOT / "samples" / "messy.yml"))
        self.assertIn("play-missing-hosts", found)
        self.assertIn("task-missing-name", found)
        self.assertIn("prefer-module-over-shell", found)
        self.assertIn("shell-without-guard", found)
        self.assertIn("debug-without-output", found)

    def test_invalid_yaml_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.yml"
            bad.write_text("- hosts: [unclosed\n", encoding="utf-8")
            findings = lint_playbook(bad)
        self.assertEqual(findings[0].severity, "error")
        self.assertEqual(findings[0].rule, "invalid-yaml")


if __name__ == "__main__":
    unittest.main()
