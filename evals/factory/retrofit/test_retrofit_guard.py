"""Regression suite for .claude/hooks/retrofit-guard.mjs (needs `node` on PATH).

Run from the repository root:
    python3 -m unittest discover -s evals/factory/retrofit -v
"""
from __future__ import annotations

import json
import subprocess
import unittest
from typing import Optional

from fixtures import HOOK, ROOT, Fixture, git, commit, scenario_basic


def hook(command: str, cwd: str) -> int:
    payload = json.dumps({"cwd": cwd, "tool_input": {"command": command}})
    return subprocess.run(["node", str(HOOK)], input=payload, capture_output=True, text=True).returncode


class GuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fx = scenario_basic()
        self.other = f"{self.fx.tmp}/other"
        git(self.fx.tmp, "init", "-q", "-b", "main", self.other)
        commit(self.other, "other", {"a.txt": "a\n"})

    def tearDown(self) -> None:
        self.fx.cleanup()

    def blocked(self, command: str, cwd: Optional[str] = None) -> bool:
        return hook(command, cwd or self.fx.tgt) == 2

    def test_proposed_plan_blocks_every_target_mutation(self) -> None:
        self.fx.write_plan(status="Proposed — Pending Approval")
        for cmd in ["git cherry-pick abc1234", "git merge --no-commit abc1234", "git commit -m x", "git add -A",
                    "git restore --source=HEAD -- .", "git reset --hard HEAD", "git checkout -- .", "git push origin client",
                    "git branch tmp", "git mv a b", "git stash", "git rebase main", "git -c user.name=x commit -m x"]:
            self.assertTrue(self.blocked(cmd), cmd)

    def test_proposed_plan_still_allows_read_only_analysis(self) -> None:
        self.fx.write_plan(status="Proposed — Pending Approval")
        for cmd in ["git status --porcelain", "git log --oneline -3", "git diff --name-status a b", "git fetch -q --no-tags ../src HEAD",
                    "git merge-base HEAD abc1234", "git merge-tree --write-tree --name-only HEAD abc1234", "git rev-parse HEAD",
                    "git branch --list", "git branch -a", "git show HEAD", "ls -la", "python3 retrofit.py analyze --source a --target b"]:
            self.assertFalse(self.blocked(cmd), cmd)

    def test_unfilled_status_cell_counts_as_proposed(self) -> None:
        self.fx.write_plan(status="Proposed — Pending Approval / Approved / Applied / Rejected")
        self.assertTrue(self.blocked("git commit -m x"))

    def test_approved_plan_allows_apply_but_never_push(self) -> None:
        self.fx.write_plan(status="Approved")
        for cmd in ["git cherry-pick --no-commit abc1234", "git commit -q -C abc1234", "git restore --source=HEAD -- docs", "git mv a b"]:
            self.assertFalse(self.blocked(cmd), cmd)
        self.assertTrue(self.blocked("git push origin client"))

    def test_applied_and_rejected_plans_leave_git_alone(self) -> None:
        for status in ("Applied", "Rejected"):
            self.fx.write_plan(status=status)
            for cmd in ["git commit -m x", "git push origin client", "git cherry-pick abc1234"]:
                self.assertFalse(self.blocked(cmd), f"{status}: {cmd}")

    def test_no_plan_means_no_restriction(self) -> None:
        for cmd in ["git commit -m x", "git cherry-pick abc1234", "git push origin client"]:
            self.assertFalse(self.blocked(cmd), cmd)

    def test_commands_aimed_at_another_repo_are_judged_by_that_repo(self) -> None:
        self.fx.write_plan(status="Proposed — Pending Approval")
        self.assertFalse(self.blocked(f"cd {self.other} && git cherry-pick abc1234"))
        self.assertFalse(self.blocked(f"git -C {self.other} commit -m x"))
        self.assertTrue(self.blocked(f"cd {self.fx.tgt} && git commit -m x", cwd=self.other))
        self.assertTrue(self.blocked(f"git -C {self.fx.tgt} commit -m x", cwd=self.fx.tmp))

    def test_rehearsal_in_a_fresh_clone_is_allowed(self) -> None:
        self.fx.write_plan(status="Proposed — Pending Approval")
        cmd = f"git clone -q {self.fx.tgt} {self.fx.tmp}/reh && cd {self.fx.tmp}/reh && git cherry-pick --no-commit abc1234"
        self.assertFalse(self.blocked(cmd))

    def test_unresolvable_path_is_judged_by_the_session_repo(self) -> None:
        self.fx.write_plan(status="Proposed — Pending Approval")
        self.assertTrue(self.blocked("cd $CLONE && git cherry-pick abc1234"))

    def test_malformed_input_never_blocks(self) -> None:
        p = subprocess.run(["node", str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)


class WiringTests(unittest.TestCase):
    def test_hook_is_registered_for_bash_pre_tool_use(self) -> None:
        settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
        bash = [h for entry in settings["hooks"]["PreToolUse"] if entry["matcher"] == "Bash" for h in entry["hooks"]]
        self.assertIn("node .claude/hooks/retrofit-guard.mjs", [h["command"] for h in bash])


if __name__ == "__main__":
    unittest.main()
