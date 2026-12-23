import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/dependabot-auto-merge.yml").read_text()


def security_step():
    step = WORKFLOW.split("      - name: Check security update association\n", 1)[1]
    script = step.split("        run: |\n", 1)[1].split("\n      - name:", 1)[0]
    return "\n".join(line[10:] for line in script.splitlines() if line.startswith("          "))


class DependabotAutoMergeTest(unittest.TestCase):
    def run_lookup(self, output, exit_code=0):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            gh = path / "gh"
            gh.write_text('#!/bin/bash\nprintf "%s" "$MOCK_GH_OUTPUT"\nexit "$MOCK_GH_EXIT"\n')
            gh.chmod(0o755)
            result_file = path / "output"
            env = os.environ.copy()
            env.update({
                "PATH": f"{directory}:{env['PATH']}",
                "REPOSITORY_OWNER": "example",
                "REPOSITORY_NAME": "service",
                "PR_NUMBER": "42",
                "GITHUB_OUTPUT": str(result_file),
                "MOCK_GH_OUTPUT": output,
                "MOCK_GH_EXIT": str(exit_code),
            })
            result = subprocess.run(
                ["bash", "-c", security_step()], env=env, text=True, capture_output=True
            )
            return result.returncode, result_file.read_text() if result_file.exists() else ""

    def test_only_linked_pull_request_is_selected(self):
        for output, expected in (("", "false"), ("12\n42\n99\n", "true"), ("12\n99\n", "false")):
            with self.subTest(output=output):
                code, result = self.run_lookup(output)
                self.assertEqual(code, 0)
                self.assertEqual(result, f"security-update={expected}\n")

    def test_lookup_failure_does_not_enable_merge(self):
        code, result = self.run_lookup("", exit_code=1)
        self.assertNotEqual(code, 0)
        self.assertEqual(result, "")
