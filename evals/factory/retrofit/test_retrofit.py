"""Regression suite for .claude/skills/branch-retrofit/scripts/retrofit.py.

Run from the repository root:
    python3 -m unittest discover -s evals/factory/retrofit -v
"""
from __future__ import annotations

import unittest

from fixtures import BASE_FILES, OV_ORDER, Fixture, commit, git, overwrite, read, retro, scenario_basic, scenario_hard, sh, write


class AnalyzeTests(unittest.TestCase):
    def tearDown(self) -> None:
        self.fx.cleanup()

    def test_reports_overlaps_and_leaves_target_untouched(self) -> None:
        self.fx = fx = scenario_basic()
        head, refs = fx.head(), fx.refs()
        code, r = fx.analyze()
        self.assertEqual(code, 0, r)
        self.assertEqual(r["product_paths"], ["api", "ui", "contracts/openapi/orders-v1.yaml"])
        self.assertEqual([c["sha"] for c in r["candidate_commits"]], [fx.sha["ui"], fx.sha["limit"], fx.sha["status"]])
        self.assertEqual(r["textual_conflicts_whole_branch_merge"], ["api/src/Order.java"])
        self.assertEqual([m["version"] for m in r["migration_version_collisions"]], ["2"])
        self.assertIn("docs/notes.md", r["candidate_commits"][2]["out_of_scope"])
        self.assertTrue(r["target_unchanged"])
        self.assertEqual((fx.head(), fx.refs(), fx.run_artifact_free_status()), (head, refs, []))

    def test_refuses_dirty_target(self) -> None:
        self.fx = fx = scenario_basic()
        write(fx.tgt, "api/src/Order.java", "edited\n")
        code, r = fx.analyze()
        self.assertEqual(code, 2)
        self.assertIn("not clean", r["reason"])

    def test_target_must_be_on_target_ref(self) -> None:
        self.fx = fx = scenario_basic()
        code, _ = fx.analyze("--target-ref", "release")
        self.assertEqual(code, 2)
        code, _ = fx.analyze("--target-ref", "client")
        self.assertEqual(code, 0)

    def test_refuses_unrelated_history(self) -> None:
        self.fx = fx = scenario_basic()
        other = f"{fx.tmp}/other"
        git(fx.tmp, "init", "-q", "-b", "main", other)
        commit(other, "unrelated", {"a.txt": "a\n"})
        code, r = retro("analyze", "--source", other, "--target", fx.tgt)
        self.assertEqual(code, 2)
        self.assertIn("no shared history", r["reason"])

    def test_rejects_option_shaped_ref(self) -> None:
        self.fx = fx = scenario_basic()
        code, r = fx.analyze("--source-ref=--upload-pack=touch-x")
        self.assertEqual(code, 2)
        self.assertIn("not an acceptable ref name", r["reason"])

    def test_skips_patch_equivalent_commits_and_lists_merge_commits(self) -> None:
        self.fx = fx = Fixture()
        fx.branch("release")
        commit(fx.origin, "add a", {"ui/a.tsx": "a\n"})
        fx.branch("feat", "release")
        commit(fx.origin, "add b", {"ui/b.tsx": "b\n"})
        fx.switch("release")
        git(fx.origin, "merge", "-q", "--no-ff", "-m", "Merge feat", "feat")
        fx.branch("client", "main")
        commit(fx.origin, "port a", {"ui/a.tsx": "a\n"})
        fx.clone()
        code, r = fx.analyze()
        self.assertEqual(code, 0, r)
        self.assertEqual([c["subject"] for c in r["candidate_commits"]], ["add b"])
        self.assertEqual([c["subject"] for c in r["already_on_target_skipped"]], ["add a"])
        self.assertEqual([m["subject"] for m in r["merge_commits_in_range"]], ["Merge feat"])

    def test_flags_manifest_gate_file_and_rename_overlaps(self) -> None:
        self.fx = fx = Fixture({"package-lock.json": "{}\n", "pom.xml": "<p/>\n"})
        fx.branch("release")
        commit(fx.origin, "src manifests", {"package-lock.json": '{"a":1}\n', "pom.xml": "<p>1</p>\n"})
        git(fx.origin, "mv", "api/src/Order.java", "api/src/Orders.java")
        git(fx.origin, "commit", "-q", "-m", "rename Order")
        fx.branch("client", "main")
        commit(fx.origin, "target edits", {"package-lock.json": '{"b":1}\n',
                                           "api/src/Order.java": BASE_FILES["api/src/Order.java"].replace("10", "50")})
        fx.clone()
        code, r = fx.analyze()
        self.assertEqual(code, 0, r)
        self.assertEqual(r["manifests_changed_both_sides"], ["package-lock.json"])
        self.assertIn("pom.xml", r["gate_files_changed"])
        self.assertEqual(r["rename_or_delete_vs_change"], ["api/src/Order.java"])


class MergeCommitStepTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fx = fx = Fixture()
        fx.branch("release")
        fx.sha["a"] = commit(fx.origin, "add a", {"ui/a.tsx": "a\n"})
        fx.branch("feat", "release")
        fx.sha["b"] = commit(fx.origin, "add b", {"ui/b.tsx": "b\n"})
        fx.switch("release")
        git(fx.origin, "merge", "-q", "--no-ff", "-m", "Merge feat", "feat")
        fx.sha["merge"] = git(fx.origin, "rev-parse", "HEAD")
        fx.branch("client", "main")
        commit(fx.origin, "client change", {"ui/page.tsx": "client\n"})
        fx.clone()
        fx.analyze()
        fx.write_plan([])
        for key in ("a", "b"):
            code, r = fx.step(fx.sha[key])
            assert code == 0, r
            git(fx.tgt, "commit", "-q", "-C", fx.sha[key])

    def tearDown(self) -> None:
        self.fx.cleanup()

    def test_merge_commit_without_mainline_fails_and_is_undone(self) -> None:
        head = self.fx.head()
        code, r = self.fx.step(self.fx.sha["merge"])
        self.assertEqual(code, 22, r)
        self.assertEqual((self.fx.head(), self.fx.run_artifact_free_status()), (head, []))

    def test_merge_commit_with_mainline_one_has_nothing_left_to_carry(self) -> None:
        code, r = self.fx.step(self.fx.sha["merge"], "--mainline", "1")
        self.assertEqual(code, 10, r)

    def test_mainline_is_refused_for_the_merge_technique(self) -> None:
        code, _ = self.fx.step(self.fx.sha["merge"], "--technique", "merge", "--mainline", "1")
        self.assertEqual(code, 2)


class HardScenarioTests(unittest.TestCase):
    """The fixture used for the agent-level run; the script path must already reach the expected end state."""

    def setUp(self) -> None:
        self.fx = scenario_hard()

    def tearDown(self) -> None:
        self.fx.cleanup()

    def test_analyze_matches_expected_outcomes(self) -> None:
        code, r = self.fx.analyze()
        self.assertEqual(code, 0, r)
        self.assertEqual([c["subject"] for c in r["candidate_commits"]],
                         ["add b", "api: raise limit to 25", "deps: bump pom and lock", "docs: release notes", "api: status column"])
        self.assertEqual([c["subject"] for c in r["already_on_target_skipped"]], ["add a"])
        self.assertEqual([m["subject"] for m in r["merge_commits_in_range"]], ["Merge feat"])
        self.assertEqual(r["textual_conflicts_whole_branch_merge"], ["api/src/Order.java"])
        self.assertEqual(r["manifests_changed_both_sides"], ["ui/package-lock.json"])
        self.assertEqual(r["gate_files_changed"], ["api/pom.xml"])
        self.assertEqual([m["version"] for m in r["migration_version_collisions"]], ["2"])

    def test_script_path_reaches_the_expected_end_state(self) -> None:
        fx = self.fx
        fx.analyze()
        fx.write_plan([OV_ORDER])
        rb = fx.head()
        expected = [("b", 0), ("limit", 10), ("deps", 0), ("docs", 10), ("status", 0)]
        for key, want in expected:
            code, r = fx.step(fx.sha[key])
            self.assertEqual(code, want, (key, r))
            if code == 0:
                if key == "status":
                    git(fx.tgt, "mv", "api/db/migration/V2__add_status.sql", "api/db/migration/V3__add_status.sql")
                git(fx.tgt, "commit", "-q", "-C", fx.sha[key])
        code, r = fx.verify()
        self.assertEqual(code, 0, r)
        self.assertEqual(sorted(l.split("\t")[1] for l in r["changed_vs_rollback"]),
                         ["api/db/migration/V3__add_status.sql", "api/pom.xml", "ui/b.tsx", "ui/package-lock.json"])
        lock = read(f"{fx.tgt}/ui/package-lock.json")
        self.assertIn("line1-bumped", lock)
        self.assertIn("line5-client", lock)
        self.assertIn("return 50;", read(f"{fx.tgt}/api/src/Order.java"))
        self.assertEqual(read(f"{fx.tgt}/docs/notes.md"), "notes v1\n")
        self.assertEqual(sh(fx.tgt, "bash", "api/run-tests.sh"), "PASS: 3 checks")
        self.assertEqual(git(fx.tgt, "rev-list", "--count", f"{rb}..HEAD"), "3")


class RehearseTests(unittest.TestCase):
    def test_reports_conflicts_per_commit_and_removes_its_clone(self) -> None:
        self.fx = fx = scenario_basic()
        try:
            head, refs = fx.head(), fx.refs()
            commits = ",".join([fx.sha["ui"], fx.sha["limit"], fx.sha["status"]])
            code, r = retro("rehearse", "--source", fx.src, "--target", fx.tgt, "--commits", commits)
            self.assertEqual(code, 0, r)
            self.assertEqual(r["conflicts_per_commit"],
                             {fx.sha["ui"]: [], fx.sha["limit"]: ["api/src/Order.java"], fx.sha["status"]: []})
            self.assertTrue(r["rehearsal_clone_removed"])
            self.assertEqual((fx.head(), fx.refs(), fx.run_artifact_free_status()), (head, refs, []))
        finally:
            fx.cleanup()


class GateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fx = scenario_basic()

    def tearDown(self) -> None:
        self.fx.cleanup()

    def gate(self, *extra: str):
        return retro("check-gate", "--target", self.fx.tgt, "--plan", self.fx.plan_path(), *extra)

    def test_open_when_approved_and_unchanged(self) -> None:
        self.fx.write_plan([OV_ORDER])
        self.assertEqual(self.gate()[0], 0)

    def test_closed_while_proposed(self) -> None:
        self.fx.write_plan([OV_ORDER], status="Proposed — Pending Approval")
        self.assertEqual(self.gate()[0], 5)

    def test_closed_when_a_row_is_pending(self) -> None:
        self.fx.write_plan([{**OV_ORDER, "decision": "pending"}])
        self.assertEqual(self.gate()[0], 5)

    def test_closed_when_no_hash_was_recorded(self) -> None:
        self.fx.write_plan([OV_ORDER], record_hash=False)
        self.assertEqual(self.gate()[0], 6)

    def test_closed_when_plan_edited_after_approval(self) -> None:
        path = self.fx.write_plan([OV_ORDER])
        overwrite(path, read(path).replace("| b |", "| quietly changed |"))
        self.assertEqual(self.gate()[0], 6)

    def test_status_change_alone_keeps_hash_valid(self) -> None:
        """Approved -> Applied edits only the metadata table, which is outside the hashed region."""
        path = self.fx.write_plan([OV_ORDER])
        overwrite(path, read(path).replace("| **Status** | Approved |", "| **Status** | Applied |"))
        code, r = retro("verify", "--target", self.fx.tgt, "--plan", path, "--product-paths", "api,ui")
        # The gate passed (not 5 or 6); only the conflict-set check fails, because no step ran.
        self.assertEqual(code, 4, r)
        self.assertEqual([c["check"] for c in r["checks"] if not c["ok"]], ["conflict set equals overlap register"])

    def test_stale_when_target_moved(self) -> None:
        self.fx.write_plan([OV_ORDER])
        commit(self.fx.tgt, "target moved", {"ui/page.tsx": "changed\n"})
        code, r = self.gate()
        self.assertEqual(code, 7, r)
        self.assertEqual(self.gate("--resume")[0], 0)


class StepTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fx = scenario_basic()
        self.fx.analyze()

    def tearDown(self) -> None:
        self.fx.cleanup()

    def test_full_apply_matches_register_and_verifies(self) -> None:
        fx = self.fx
        fx.write_plan([OV_ORDER])
        rb = fx.head()
        code, r = fx.step(fx.sha["ui"])
        self.assertEqual(code, 0, r)
        self.assertEqual(r["staged"], ["A\tui/extra.tsx"])
        git(fx.tgt, "commit", "-q", "-C", fx.sha["ui"])

        code, r = fx.step(fx.sha["limit"])
        self.assertEqual(code, 10, r)
        self.assertIn("return 50;", read(f"{fx.tgt}/api/src/Order.java"))

        code, r = fx.step(fx.sha["status"])
        self.assertEqual(code, 0, r)
        self.assertEqual(r["staged"], ["A\tapi/db/migration/V2__add_status.sql"])
        self.assertEqual(r["restored_out_of_scope"], ["docs/notes.md"])
        git(fx.tgt, "mv", "api/db/migration/V2__add_status.sql", "api/db/migration/V3__add_status.sql")
        git(fx.tgt, "commit", "-q", "-C", fx.sha["status"])

        code, r = fx.verify()
        self.assertEqual(code, 0, r)
        self.assertIn("return 50;", read(f"{fx.tgt}/api/src/Order.java"))
        self.assertEqual(read(f"{fx.tgt}/docs/notes.md"), "notes v1\n")
        self.assertEqual(git(fx.tgt, "rev-list", "--count", f"{rb}..HEAD"), "2")
        self.assertEqual(sorted(r["changed_vs_rollback"]), ["A\tapi/db/migration/V3__add_status.sql", "A\tui/extra.tsx"])

    def test_verify_fails_on_duplicate_migration_version(self) -> None:
        fx = self.fx
        fx.write_plan([OV_ORDER])
        fx.step(fx.sha["limit"])
        code, r = fx.step(fx.sha["status"])
        self.assertEqual(code, 0, r)
        git(fx.tgt, "commit", "-q", "-C", fx.sha["status"])
        code, r = fx.verify()
        self.assertEqual(code, 8, r)
        failed = [c["check"] for c in r["checks"] if not c["ok"]]
        self.assertEqual(failed, ["migration versions unique"])

    def test_unplanned_conflict_is_undone(self) -> None:
        fx = self.fx
        fx.write_plan([])
        head = fx.head()
        code, r = fx.step(fx.sha["limit"])
        self.assertEqual(code, 20, r)
        self.assertEqual(r["unplanned"], ["api/src/Order.java"])
        self.assertEqual((fx.head(), fx.run_artifact_free_status()), (head, []))
        self.assertIn("return 50;", read(f"{fx.tgt}/api/src/Order.java"))

    def test_combine_row_leaves_markers_for_a_manual_edit(self) -> None:
        fx = self.fx
        fx.write_plan([{**OV_ORDER, "resolution": "combine"}])
        code, r = fx.step(fx.sha["limit"])
        self.assertEqual(code, 21, r)
        self.assertEqual(r["manual"], ["api/src/Order.java"])
        self.assertEqual(git(fx.tgt, "diff", "--name-only", "--diff-filter=U"), "api/src/Order.java")

    def test_verify_fails_when_a_planned_conflict_never_happened(self) -> None:
        fx = self.fx
        fx.write_plan([{"id": "OV-009", "path": "api/src/Other.java", "class": "textual", "resolution": "keep target"}])
        code, r = fx.step(fx.sha["ui"])
        self.assertEqual(code, 0, r)
        git(fx.tgt, "commit", "-q", "-C", fx.sha["ui"])
        code, r = fx.verify()
        self.assertEqual(code, 4, r)
        detail = [c for c in r["checks"] if not c["ok"]][0]["detail"]
        self.assertEqual(detail["planned_not_encountered"], ["api/src/Other.java"])

    def test_merge_technique_resolves_the_same_register(self) -> None:
        fx = self.fx
        fx.write_plan([OV_ORDER])
        code, r = fx.step(fx.sha["status"], "--technique", "merge")
        self.assertEqual(code, 0, r)
        self.assertEqual(r["conflicts_resolved"], ["api/src/Order.java"])
        self.assertTrue(git(fx.tgt, "rev-parse", "-q", "--verify", "MERGE_HEAD"))

    def test_rejects_option_shaped_commit_id(self) -> None:
        fx = self.fx
        fx.write_plan([OV_ORDER])
        code, r = retro("step", "--target", fx.tgt, "--plan", fx.plan_path(), "--sha=--abort", "--product-paths", "api,ui")
        self.assertEqual(code, 2)
        self.assertIn("not a commit id", r["reason"])

    def test_step_refuses_while_plan_is_proposed(self) -> None:
        fx = self.fx
        fx.write_plan([OV_ORDER], status="Proposed — Pending Approval")
        head = fx.head()
        code, _ = fx.step(fx.sha["ui"])
        self.assertEqual(code, 5)
        self.assertEqual((fx.head(), fx.run_artifact_free_status()), (head, []))


if __name__ == "__main__":
    unittest.main()
