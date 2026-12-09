#!/usr/bin/env python3
"""Deterministic git helper for /retrofit-branch (change-agent mode `retrofit`).

Runtime: Python 3.8+ standard library and the `git` binary (2.38+ for `merge-tree --write-tree`).
No third-party packages. No network access beyond what `git fetch <local path>` needs (none).
Prints JSON on stdout. Exit codes are part of the contract:

   0  ok
   2  precondition failed (bad input, not a repo, no shared history, target not on target_ref, dirty target)
   3  analysis changed the target (invariant breach)
   4  conflict-set mismatch against the plan's overlap register (verify)
   5  plan not Approved, or an overlap row still pending
   6  recorded plan hash missing or does not match the plan text (recorded when the plan was presented)
   7  target moved since the rollback point, or is dirty
   8  verify check failed (conflict markers, unmerged paths, out-of-scope change, duplicate migration)
  10  step: nothing in scope left to commit
  20  step: unplanned conflict; the step was undone
  21  step: conflict on a `combine` row; markers left in place for a manual edit
  22  git failed for another reason (a step is undone first)

Subcommands: analyze, rehearse, plan-hash, check-gate, step, verify.
Never pushes, rebases, amends, or resets onto a remote ref. Never writes to the source checkout.
`step` stages changes only; the caller commits (so `git commit` stays a permission prompt).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

JSON = Dict[str, Any]

RUN_ARTIFACT_PREFIXES: Tuple[str, ...] = ("artifacts/retrofit/", "artifacts/audit/", "artifacts/test-results")
MANIFESTS = {"pom.xml", "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "build.gradle",
             "build.gradle.kts", "requirements.txt", "poetry.lock", "go.mod", "go.sum", "Cargo.toml", "Cargo.lock"}
GATE_FILE_RE = re.compile(r"(^|/)pom\.xml$|(^|/)jacoco\.xml$|^\.github/workflows/")
MIGRATION_RE = re.compile(r"(^|/)V(\d+(?:[._]\d+)*)__[^/]*$")
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
REF_RE = re.compile(r"^[A-Za-z0-9_./@{}^~:+-]+$")
IDENT = ["-c", "user.name=retrofit-rehearsal", "-c", "user.email=retrofit-rehearsal@localhost"]


class Stop(Exception):
    """A defined stop with an exit code; the reason and any extra fields are printed as JSON."""

    def __init__(self, code: int, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code, self.message, self.extra = code, message, extra


# ----------------------------------------------------------------------------- input validation
def valid_sha(value: str) -> str:
    if not SHA_RE.match(value):
        raise Stop(2, f"not a commit id: {value!r}")
    return value


def valid_ref(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if value.startswith("-") or not REF_RE.match(value):
        raise Stop(2, f"not an acceptable ref name: {value!r}")
    return value


def existing_dir(value: str, label: str) -> str:
    path = os.path.realpath(value)
    if not os.path.isdir(path):
        raise Stop(2, f"{label} is not a directory: {value}")
    return path


def existing_file(value: str, label: str) -> str:
    path = os.path.realpath(value)
    if not os.path.isfile(path):
        raise Stop(2, f"{label} is not a file: {value}")
    return path


# ----------------------------------------------------------------------------- git plumbing
def git(repo: str, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    p = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise Stop(22, f"git {' '.join(args)} failed: {p.stderr.strip() or p.stdout.strip()}")
    return p


def out(repo: str, *args: str) -> str:
    return git(repo, *args).stdout.strip()


def lines(text: str) -> List[str]:
    return [l for l in text.splitlines() if l]


def is_run_artifact(path: str) -> bool:
    return path.startswith(RUN_ARTIFACT_PREFIXES)


def dirty_paths(repo: str) -> List[str]:
    """Paths with changes, ignoring this command's own run artifacts."""
    paths = []
    for l in out(repo, "status", "--porcelain", "--untracked-files=all").splitlines():
        p = l[3:].split(" -> ")[-1].strip('"')
        if not is_run_artifact(p):
            paths.append(p)
    return paths


def snapshot(repo: str) -> JSON:
    with open(os.path.join(out(repo, "rev-parse", "--absolute-git-dir"), "config"), "rb") as f:
        cfg_hash = hashlib.sha256(f.read()).hexdigest()
    return {"head": out(repo, "rev-parse", "HEAD"), "dirty": dirty_paths(repo),
            "refs": hashlib.sha256(out(repo, "for-each-ref").encode()).hexdigest(), "config": cfg_hash,
            "branch": git(repo, "symbolic-ref", "--short", "-q", "HEAD", check=False).stdout.strip()}


def product_paths_from_config(repo: str) -> Optional[List[str]]:
    cfg = os.path.join(repo, ".claude", "config.yaml")
    if not os.path.isfile(cfg):
        return None
    found: List[str] = []
    in_modules = False
    with open(cfg, encoding="utf-8") as f:
        for l in f:
            if re.match(r"^modules:\s*$", l):
                in_modules = True
                continue
            if in_modules and re.match(r"^\S", l):
                in_modules = False
            m = re.match(r"^\s+(api|ui|python|openapi):\s*[\"']?([^\"'#\n]+?)[\"']?\s*(#.*)?$", l) if in_modules else None
            if m and "<" not in m.group(2):
                found.append(m.group(2).strip())
    return found or None


def parse_product_paths(arg: Optional[str], repo: str) -> Optional[List[str]]:
    if arg:
        return [p.strip() for p in arg.split(",") if p.strip()]
    return product_paths_from_config(repo)


def in_scope(path: str, product_paths: Sequence[str]) -> bool:
    return any(path == p.rstrip("/") or path.startswith(p.rstrip("/") + "/") for p in product_paths)


def name_status(repo: str, a: str, b: str) -> Dict[str, JSON]:
    res: Dict[str, JSON] = {}
    for l in lines(out(repo, "diff", "--name-status", "-M", a, b)):
        parts = l.split("\t")
        res[parts[-1]] = {"status": parts[0][0], "from": parts[1] if parts[0][0] == "R" else None}
    return res


def fetch_source(target: str, source: str, ref: Optional[str]) -> str:
    git(target, "fetch", "-q", "--no-tags", source, ref or "HEAD")
    return out(target, "rev-parse", "FETCH_HEAD")


def check_target_ref(target: str, target_ref: Optional[str]) -> None:
    """The command never switches branches: the target must already be on target_ref."""
    if not target_ref:
        return
    head = out(target, "rev-parse", "HEAD")
    p = git(target, "rev-parse", "--verify", "-q", f"{target_ref}^{{commit}}", check=False)
    if p.returncode != 0 or p.stdout.strip() != head:
        raise Stop(2, f"target is not at target_ref '{target_ref}' (HEAD {head[:7]}); the command never switches branches")
    if git(target, "show-ref", "--verify", "-q", f"refs/heads/{target_ref}", check=False).returncode == 0:
        cur = git(target, "symbolic-ref", "--short", "-q", "HEAD", check=False).stdout.strip()
        if cur != target_ref:
            raise Stop(2, f"target is on '{cur or 'a detached HEAD'}', not on target_ref '{target_ref}'")


# ----------------------------------------------------------------------------- analyze
def structural_conflicts(src: Dict[str, JSON], tgt: Dict[str, JSON]) -> List[str]:
    """Paths deleted or renamed on one side and changed on the other."""
    found: Set[str] = set()
    for mine, theirs in ((src, tgt), (tgt, src)):
        for path, c in mine.items():
            old = c["from"] if c["status"] == "R" else path
            if c["status"] in "DR" and old in theirs:
                found.add(old)
    return sorted(found)


def cmd_analyze(a: argparse.Namespace) -> JSON:
    src, tgt = existing_dir(a.source, "source"), existing_dir(a.target, "target")
    source_ref, target_ref = valid_ref(a.source_ref), valid_ref(a.target_ref)
    for label, p in (("source", src), ("target", tgt)):
        if git(p, "rev-parse", "--git-dir", check=False).returncode != 0:
            raise Stop(2, f"{label} checkout is not a git repository: {p}")
    check_target_ref(tgt, target_ref)
    before = snapshot(tgt)
    if before["dirty"]:
        raise Stop(2, "target working tree is not clean", dirty=before["dirty"])
    src_sha = fetch_source(tgt, src, source_ref)
    mb = git(tgt, "merge-base", "HEAD", src_sha, check=False)
    if mb.returncode != 0:
        raise Stop(2, "no shared history between the checkouts; /retrofit-branch needs two branches of one repo")
    base, head = mb.stdout.strip(), before["head"]
    product = parse_product_paths(a.product_paths, tgt)

    src_changes, tgt_changes = name_status(tgt, base, src_sha), name_status(tgt, base, head)
    ahead_t, ahead_s = out(tgt, "rev-list", "--left-right", "--count", f"{head}...{src_sha}").split()

    sym = f"{head}...{src_sha}"
    all_right = lines(out(tgt, "rev-list", "--reverse", "--no-merges", "--right-only", sym))
    candidates = lines(out(tgt, "rev-list", "--reverse", "--no-merges", "--cherry-pick", "--right-only", sym))
    skipped = [c for c in all_right if c not in candidates]
    merges = lines(out(tgt, "rev-list", "--reverse", "--merges", "--right-only", sym))

    def describe(sha: str) -> JSON:
        paths = lines(out(tgt, "diff-tree", "--no-commit-id", "--name-only", "-r", sha))
        return {"sha": sha, "subject": out(tgt, "log", "-1", "--format=%s", sha),
                "in_scope": [p for p in paths if product and in_scope(p, product)],
                "out_of_scope": [p for p in paths if not (product and in_scope(p, product))]}

    mt = git(tgt, "merge-tree", "--write-tree", "--name-only", head, src_sha, check=False)
    textual: List[str] = []
    if mt.returncode == 1:
        for l in mt.stdout.splitlines()[1:]:
            if not l.strip():
                break
            textual.append(l.strip())
    elif mt.returncode != 0:
        raise Stop(22, f"git merge-tree failed: {mt.stderr.strip()}")

    def added_versions(changes: Dict[str, JSON]) -> Dict[str, str]:
        return {m.group(2): p for p, c in changes.items() if c["status"] == "A" for m in [MIGRATION_RE.search(p)] if m}

    sv, tv = added_versions(src_changes), added_versions(tgt_changes)
    all_changed = set(src_changes) | set(tgt_changes)

    after = snapshot(tgt)
    if before != after:
        raise Stop(3, "analysis changed the target", before=before, after=after)

    return {
        "source": {"path": src, "sha": src_sha}, "target": {"path": tgt, "sha": head, "branch": before["branch"]},
        "merge_base": base, "ahead": {"target": int(ahead_t), "source": int(ahead_s)},
        "product_paths": product, "needs_question": [] if product else ["product_paths"],
        "candidate_commits": [describe(c) for c in candidates],
        "already_on_target_skipped": [describe(c) for c in skipped],
        "merge_commits_in_range": [{"sha": m, "subject": out(tgt, "log", "-1", "--format=%s", m)} for m in merges],
        "paths_changed_both_sides": sorted(set(src_changes) & set(tgt_changes)),
        "textual_conflicts_whole_branch_merge": textual,
        "migration_version_collisions": [{"version": v, "source": sv[v], "target": tv[v]} for v in sorted(set(sv) & set(tv))],
        "manifests_changed_both_sides": sorted(p for p in set(src_changes) & set(tgt_changes) if os.path.basename(p) in MANIFESTS),
        "gate_files_changed": sorted(p for p in all_changed if GATE_FILE_RE.search(p)),
        "rename_or_delete_vs_change": structural_conflicts(src_changes, tgt_changes),
        "target_unchanged": True,
    }


# ----------------------------------------------------------------------------- rehearse
def cmd_rehearse(a: argparse.Namespace) -> JSON:
    src, tgt = existing_dir(a.source, "source"), existing_dir(a.target, "target")
    source_ref, target_ref = valid_ref(a.source_ref), valid_ref(a.target_ref)
    shas = [valid_sha(s.strip()) for s in a.commits.split(",") if s.strip()]
    check_target_ref(tgt, target_ref)
    before = snapshot(tgt)
    src_sha = fetch_source(tgt, src, source_ref)
    tmp = tempfile.mkdtemp(prefix="retrofit-rehearsal-")
    result: Dict[str, List[str]] = {}
    try:
        clone = os.path.join(tmp, "clone")
        git(tmp, "clone", "-q", "--no-hardlinks", tgt, clone)
        git(clone, "fetch", "-q", "--no-tags", src, source_ref or "HEAD")
        for sha in shas:
            git(clone, "cherry-pick", "--no-commit", sha, check=False)
            unmerged = lines(out(clone, "diff", "--name-only", "--diff-filter=U"))
            result[sha] = unmerged
            for f in unmerged:
                git(clone, "checkout", "--theirs", "--", f, check=False)
                git(clone, "add", "--", f, check=False)
            if git(clone, "diff", "--cached", "--quiet", check=False).returncode != 0:
                git(clone, *IDENT, "commit", "-q", "-C", sha)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if snapshot(tgt) != before:
        raise Stop(3, "rehearsal changed the target")
    return {"source_sha": src_sha, "conflicts_per_commit": result, "rehearsal_clone_removed": True, "target_unchanged": True,
            "note": "approximation: each conflict is resolved with the source's version only so later commits can apply"}


# ----------------------------------------------------------------------------- plan parsing
def read_plan(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def plan_status(text: str) -> str:
    m = re.search(r"^\|\s*\*\*Status\*\*\s*\|\s*([^|]*)\|", text, re.M)
    if not m or "/" in m.group(1):
        return "Proposed"
    w = re.match(r"\s*([A-Za-z]+)", m.group(1))
    return w.group(1) if w else "Proposed"


def plan_hash(text: str) -> str:
    """sha256 of the approved content: from '## Checkouts' up to (excluding) '## Execution log'."""
    ls = text.splitlines()
    try:
        s = next(i for i, l in enumerate(ls) if l.startswith("## Checkouts"))
        e = next(i for i, l in enumerate(ls) if l.startswith("## Execution log"))
    except StopIteration:
        raise Stop(6, "plan lacks the '## Checkouts' or '## Execution log' heading; cannot hash it")
    return hashlib.sha256("\n".join(l.rstrip() for l in ls[s:e]).encode()).hexdigest()


def recorded_hash(text: str) -> Optional[str]:
    """The hash written into the plan when it was presented for approval."""
    m = re.search(r"\*\*Plan hash \(sha256\):\*\*\s*`?([0-9a-f]{64})`?", text)
    return m.group(1) if m else None


def rollback_point(text: str) -> Optional[str]:
    m = re.search(r"\*\*Rollback point\*\*\s*\|[^|\n]*?([0-9a-f]{40})", text)
    return m.group(1) if m else None


def parse_register(text: str) -> List[Dict[str, str]]:
    ls = text.splitlines()
    try:
        start = next(i for i, l in enumerate(ls) if l.strip().lower().startswith("## overlap register"))
    except StopIteration:
        raise Stop(5, "plan has no '## Overlap register' section")
    header: Optional[List[str]] = None
    rows: List[Dict[str, str]] = []
    for l in ls[start + 1:]:
        if l.startswith("## "):
            break
        if not l.strip().startswith("|"):
            continue
        cells = [c.strip().strip("`").strip() for c in l.strip().strip("|").split("|")]
        if header is None:
            if "resolution" in [c.lower() for c in cells]:
                header = [c.lower() for c in cells]
            continue
        if not set("".join(cells)) - set("-: "):
            continue
        if len(cells) == len(header):
            row = dict(zip(header, cells))
            if row.get("path"):
                rows.append(row)
    return rows


def textual_rows(rows: Sequence[Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    return {r["path"]: r for r in rows if r.get("class", "").split("/")[0].strip().lower() == "textual"}


def check_gate(plan_path: str, target: str, resume: bool, allowed: Sequence[str] = ("Approved",)) -> Tuple[str, str]:
    text = read_plan(plan_path)
    status = plan_status(text)
    if status not in allowed:
        raise Stop(5, f"plan status is '{status}', not {'/'.join(allowed)}")
    pending = [r.get("id", "?") for r in parse_register(text)
               if "pending" in r.get("decision", "").lower() and "approved" not in r.get("decision", "").lower()]
    if pending:
        raise Stop(5, "overlap rows still pending a decision", rows=pending)
    recorded, current = recorded_hash(text), plan_hash(text)
    if not recorded or recorded != current:
        raise Stop(6, "recorded plan hash is missing or does not match the plan text; the plan changed after it was presented",
                   recorded=recorded, current=current)
    rb = rollback_point(text)
    if not rb:
        raise Stop(6, "plan has no 40-character rollback point")
    head = out(target, "rev-parse", "HEAD")
    if head != rb:
        ancestor = git(target, "merge-base", "--is-ancestor", rb, head, check=False).returncode == 0
        if not (resume and ancestor):
            raise Stop(7, "target HEAD is not the plan's rollback point; the plan is stale", head=head, rollback=rb)
    if not resume and dirty_paths(target):
        raise Stop(7, "target working tree is not clean", dirty=dirty_paths(target))
    return text, rb


def cmd_plan_hash(a: argparse.Namespace) -> JSON:
    return {"sha256": plan_hash(read_plan(existing_file(a.plan, "plan")))}


def cmd_check_gate(a: argparse.Namespace) -> JSON:
    _, rb = check_gate(existing_file(a.plan, "plan"), existing_dir(a.target, "target"), a.resume)
    return {"gate": "open", "rollback_point": rb}


# ----------------------------------------------------------------------------- step
def state_path(plan: str) -> str:
    return re.sub(r"\.md$", "", plan) + ".apply-state.json"


def load_state(plan: str) -> JSON:
    p = state_path(plan)
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return {"conflicts": [], "steps": []}


def save_state(plan: str, state: JSON) -> None:
    with open(state_path(plan), "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def undo_step(target: str) -> None:
    """Discard this step's staged and working-tree changes. HEAD does not move."""
    git(target, "reset", "-q", "--hard", "HEAD", check=False)


def cmd_step(a: argparse.Namespace) -> JSON:
    plan, tgt = existing_file(a.plan, "plan"), existing_dir(a.target, "target")
    sha = valid_sha(a.sha)
    text, _ = check_gate(plan, tgt, resume=True)
    product = parse_product_paths(a.product_paths, tgt)
    if not product:
        raise Stop(2, "product paths unknown; pass --product-paths")
    reg = textual_rows(parse_register(text))
    if git(tgt, "cat-file", "-e", f"{sha}^{{commit}}", check=False).returncode != 0:
        if not a.source:
            raise Stop(2, "commit not in the target's object store and no --source given")
        git(tgt, "fetch", "-q", "--no-tags", existing_dir(a.source, "source"), sha)
    if a.mainline and a.technique == "merge":
        raise Stop(2, "--mainline applies to cherry-pick only")
    mainline = ["-m", str(a.mainline)] if a.mainline else []
    base_cmd = ["merge", "--no-commit", "--no-ff", sha] if a.technique == "merge" else ["cherry-pick", "--no-commit", *mainline, sha]
    state = load_state(plan)
    p = git(tgt, *base_cmd, check=False)
    unmerged = lines(out(tgt, "diff", "--name-only", "--diff-filter=U"))
    if p.returncode != 0 and not unmerged:
        undo_step(tgt)
        raise Stop(22, f"git {base_cmd[0]} failed without a conflict: {(p.stderr or p.stdout).strip()}")
    unplanned = [f for f in unmerged if f not in reg]
    if unplanned:
        undo_step(tgt)
        raise Stop(20, "unplanned conflict; step undone, target back at its last commit. Return to the plan gate.",
                   unplanned=unplanned)
    manual: List[str] = []
    for f in unmerged:
        res = reg[f].get("resolution", "").lower()
        if res.startswith("keep target"):
            git(tgt, "checkout", "--ours", "--", f)
            git(tgt, "add", "--", f)
        elif res.startswith("take source"):
            git(tgt, "checkout", "--theirs", "--", f)
            git(tgt, "add", "--", f)
        else:
            manual.append(f)
        if f not in state["conflicts"]:
            state["conflicts"].append(f)
    touched = set(lines(out(tgt, "diff", "--cached", "--name-only"))) | set(lines(out(tgt, "diff", "--name-only")))
    outside = sorted(f for f in touched if not in_scope(f, product) and f not in unmerged)
    if outside:
        git(tgt, "restore", "--source=HEAD", "--staged", "--worktree", "--", *outside)
    state["steps"].append(sha)
    save_state(plan, state)
    if manual:
        raise Stop(21, "conflict on a `combine` row: edit to the plan's 'Resulting behavior', then `git add`",
                   manual=manual, restored_out_of_scope=outside)
    staged = lines(out(tgt, "diff", "--cached", "--name-status"))
    if not staged:
        raise Stop(10, "nothing in scope left to commit for this source commit; skip it", restored_out_of_scope=outside)
    return {"sha": sha, "staged": staged, "conflicts_resolved": unmerged, "restored_out_of_scope": outside,
            "next": f"apply any approved migration renumber, then: git commit -C {sha}"}


# ----------------------------------------------------------------------------- verify
def cmd_verify(a: argparse.Namespace) -> JSON:
    plan, tgt = existing_file(a.plan, "plan"), existing_dir(a.target, "target")
    text, rb = check_gate(plan, tgt, resume=True, allowed=("Approved", "Applied"))
    product = parse_product_paths(a.product_paths, tgt) or []
    checks: List[JSON] = []

    def record(name: str, ok: bool, detail: Any = None) -> None:
        checks.append({"check": name, "ok": ok, **({"detail": detail} if detail else {})})

    markers = git(tgt, "grep", "-n", "-e", "^<<<<<<< ", "-e", "^>>>>>>> ", "--", ".", check=False)
    record("no conflict markers", markers.returncode == 1, markers.stdout.strip().splitlines()[:5] or None)
    unmerged = lines(out(tgt, "diff", "--name-only", "--diff-filter=U"))
    record("no unmerged paths", not unmerged, unmerged or None)
    changed = set(lines(out(tgt, "diff", "--name-only", rb)))
    oos = sorted(p for p in changed if not is_run_artifact(p) and not (product and in_scope(p, product)))
    record("out-of-scope paths unchanged vs rollback point", not oos, oos or None)
    versions: Dict[str, List[str]] = {}
    for p in lines(out(tgt, "ls-files")):
        m = MIGRATION_RE.search(p)
        if m:
            versions.setdefault(m.group(2), []).append(p)
    dup = {v: ps for v, ps in versions.items() if len(ps) > 1}
    record("migration versions unique", not dup, dup or None)
    seen, planned = set(load_state(plan)["conflicts"]), set(textual_rows(parse_register(text)))
    record("conflict set equals overlap register", seen == planned,
           {"unplanned": sorted(seen - planned), "planned_not_encountered": sorted(planned - seen)} if seen != planned else None)
    if not all(c["ok"] for c in checks):
        only_set_mismatch = not checks[-1]["ok"] and all(c["ok"] for c in checks[:-1])
        raise Stop(4 if only_set_mismatch else 8, "verify failed", checks=checks)
    return {"ok": True, "checks": checks, "changed_vs_rollback": lines(out(tgt, "diff", "--name-status", rb, "HEAD"))}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p: argparse.ArgumentParser, plan: bool = False, source: bool = False) -> None:
        p.add_argument("--target", required=True)
        if source:
            p.add_argument("--source", required=True)
            p.add_argument("--source-ref")
        p.add_argument("--target-ref")
        p.add_argument("--product-paths", help="comma-separated; default: modules.* from the target's .claude/config.yaml")
        if plan:
            p.add_argument("--plan", required=True)

    p = sub.add_parser("analyze"); common(p, source=True); p.set_defaults(fn=cmd_analyze)
    p = sub.add_parser("rehearse"); common(p, source=True)
    p.add_argument("--commits", required=True, help="comma-separated, oldest first"); p.set_defaults(fn=cmd_rehearse)
    p = sub.add_parser("plan-hash"); p.add_argument("--plan", required=True); p.set_defaults(fn=cmd_plan_hash)
    p = sub.add_parser("check-gate"); common(p, plan=True)
    p.add_argument("--resume", action="store_true"); p.set_defaults(fn=cmd_check_gate)
    p = sub.add_parser("step"); common(p, plan=True)
    p.add_argument("--sha", required=True); p.add_argument("--source")
    p.add_argument("--technique", choices=["cherry-pick", "merge"], default="cherry-pick")
    p.add_argument("--mainline", type=int, choices=[1, 2], help="parent number for a merge commit (cherry-pick only)")
    p.set_defaults(fn=cmd_step)
    p = sub.add_parser("verify"); common(p, plan=True); p.set_defaults(fn=cmd_verify)
    return ap


def main(argv: Optional[Sequence[str]] = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        print(json.dumps(a.fn(a), indent=2))
        return 0
    except Stop as s:
        print(json.dumps({"stopped": s.code, "reason": s.message, **s.extra}, indent=2))
        return s.code


if __name__ == "__main__":
    sys.exit(main())
