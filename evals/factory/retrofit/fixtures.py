"""Fixtures and helpers for the /retrofit-branch regression suite. Python 3 standard library only.

Every scenario builds a throwaway origin repo with two divergent branches (`release` = source,
`client` = target) and clones each into its own checkout, mirroring how the command is used.
All temporary directories are removed with shutil.rmtree by Fixture.cleanup().
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = Path(os.environ.get("RETROFIT_SCRIPT", ROOT / ".claude/skills/branch-retrofit/scripts/retrofit.py"))
HOOK = Path(os.environ.get("RETROFIT_HOOK", ROOT / ".claude/hooks/retrofit-guard.mjs"))

BASE_FILES = {
    ".claude/config.yaml": 'modules:\n  api: "api"\n  ui: "ui"\n  openapi: "contracts/openapi/orders-v1.yaml"\n',
    "api/src/Order.java": 'class Order {\n  int limit() { return 10; }\n  String name() { return "order"; }\n}\n',
    "api/db/migration/V1__init.sql": "create table orders(id int);\n",
    "ui/page.tsx": "export const Page = () => null;\n",
    "docs/notes.md": "notes v1\n",
}


def sh(cwd: str, *args: str, check: bool = True) -> str:
    p = subprocess.run(list(args), cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise AssertionError(f"{' '.join(args)} failed in {cwd}: {p.stderr.strip() or p.stdout.strip()}")
    return p.stdout.strip()


def git(cwd: str, *args: str, check: bool = True) -> str:
    return sh(cwd, "git", "-c", "user.name=fx", "-c", "user.email=fx@example.com", *args, check=check)


def write(repo: str, rel: str, content: str) -> None:
    path = Path(repo) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def overwrite(path: str, content: str) -> None:
    Path(path).write_text(content, encoding="utf-8")


def commit(repo: str, message: str, files: Optional[Dict[str, str]] = None) -> str:
    for rel, content in (files or {}).items():
        write(repo, rel, content)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def retro(*args: str) -> Tuple[int, dict]:
    p = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    try:
        return p.returncode, json.loads(p.stdout)
    except json.JSONDecodeError:
        raise AssertionError(f"retrofit.py {' '.join(args)} gave no JSON (exit {p.returncode}): {p.stdout}{p.stderr}")


class Fixture:
    def __init__(self, base_files: Optional[Dict[str, str]] = None) -> None:
        self.tmp = tempfile.mkdtemp(prefix="retrofit-test-")
        self.origin = f"{self.tmp}/origin"
        self.src = f"{self.tmp}/src"
        self.tgt = f"{self.tmp}/tgt"
        self.sha: Dict[str, str] = {}
        git(self.tmp, "init", "-q", "-b", "main", self.origin)
        commit(self.origin, "base", {**BASE_FILES, **(base_files or {})})

    def branch(self, name: str, start: str = "main") -> None:
        git(self.origin, "checkout", "-q", "-b", name, start)

    def switch(self, name: str) -> None:
        git(self.origin, "checkout", "-q", name)

    def clone(self, source_branch: str = "release", target_branch: str = "client") -> "Fixture":
        git(self.tmp, "clone", "-q", "-b", source_branch, self.origin, self.src)
        git(self.tmp, "clone", "-q", "-b", target_branch, self.origin, self.tgt)
        return self

    def head(self) -> str:
        return git(self.tgt, "rev-parse", "HEAD")

    def refs(self) -> str:
        return git(self.tgt, "for-each-ref")

    def run_artifact_free_status(self) -> List[str]:
        return [l for l in git(self.tgt, "status", "--porcelain", "--untracked-files=all").splitlines()
                if "artifacts/" not in l]

    def plan_path(self) -> str:
        return f"{self.tgt}/artifacts/retrofit/2026-12-09-test-plan.md"

    def write_plan(self, rows: Sequence[Dict[str, str]] = (), status: str = "Approved", record_hash: bool = True,
                   rollback: Optional[str] = None) -> str:
        rb = rollback or self.head()
        reg = "\n".join(
            f"| {r['id']} | `{r['path']}` | {r['class']} | s | t | {r['resolution']} | b | p | l | explicit | "
            f"{r.get('decision', 'approved')} |" for r in rows)
        body = f"""# Retrofit Plan — test

| Field | Value |
|-------|-------|
| **Status** | {status} |

## Checkouts

| Field | Value |
|-------|-------|
| **Rollback point** | {rb} |

## Overlap register

| ID | Path | Class | Source change | Target change | Resolution | Resulting behavior | source_path | source_locator | confidence | Decision |
|----|------|-------|---------------|---------------|------------|--------------------|-------------|----------------|------------|----------|
{reg}

## Execution log

| Date | Step |
|------|------|

## Approval

"""
        write(self.tgt, "artifacts/retrofit/2026-12-09-test-plan.md", body)
        if record_hash:
            _, r = retro("plan-hash", "--plan", self.plan_path())
            overwrite(self.plan_path(), read(self.plan_path()) + f"**Approved plan hash (sha256):** `{r['sha256']}`\n")
        return self.plan_path()

    def step(self, sha: str, *extra: str) -> Tuple[int, dict]:
        return retro("step", "--target", self.tgt, "--plan", self.plan_path(), "--sha", sha,
                     "--product-paths", "api,ui", *extra)

    def verify(self) -> Tuple[int, dict]:
        return retro("verify", "--target", self.tgt, "--plan", self.plan_path(), "--product-paths", "api,ui")

    def analyze(self, *extra: str) -> Tuple[int, dict]:
        return retro("analyze", "--source", self.src, "--target", self.tgt, *extra)

    def cleanup(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)


def scenario_basic() -> Fixture:
    """Source: ui file, limit 25, status migration + notes. Target: limit 50, client migration (V2 collides)."""
    fx = Fixture()
    fx.branch("release")
    fx.sha["ui"] = commit(fx.origin, "ui: add Extra", {"ui/extra.tsx": "export const Extra = () => null;\n"})
    fx.sha["limit"] = commit(fx.origin, "api: raise limit to 25",
                             {"api/src/Order.java": BASE_FILES["api/src/Order.java"].replace("return 10;", "return 25;")})
    fx.sha["status"] = commit(fx.origin, "api: status column + notes",
                              {"api/db/migration/V2__add_status.sql": "alter table orders add status text;\n",
                               "docs/notes.md": "notes v2 release\n"})
    fx.branch("client", "main")
    commit(fx.origin, "client: limit 50",
           {"api/src/Order.java": BASE_FILES["api/src/Order.java"].replace("return 10;", "return 50;")})
    commit(fx.origin, "client: client column", {"api/db/migration/V2__add_client.sql": "alter table orders add client text;\n"})
    return fx.clone()


OV_ORDER = {"id": "OV-001", "path": "api/src/Order.java", "class": "textual", "resolution": "keep target"}
