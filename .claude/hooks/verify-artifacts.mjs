#!/usr/bin/env node
/**
 * Claude Code hook: PreToolUse (matcher: Bash) — verify sprint docs/manifest on
 * `git commit` / `git push`. Blocks the tool call (exit 2) when artifacts fail policy.
 *
 * Policy logic lives in ./lib/artifact-policy.mjs so the IDENTICAL checks run from the
 * git pre-commit hook and CI (tools/check-artifacts.mjs) — the gate is not bypassable
 * by committing outside Claude Code.
 *
 * Hook I/O contract (Claude Code):
 *   stdin  : JSON { tool_name, tool_input: { command }, ... }
 *   exit 0 : allow (stdout ignored for control)
 *   exit 2 : BLOCK the tool call; stderr is fed back to Claude as the reason
 */
import { readFileSync } from "fs";
import { spawnSync } from "child_process";
import { loadPolicy, checkArtifacts } from "./lib/artifact-policy.mjs";

function allow() {
  process.exit(0);
}

function block(reason) {
  process.stderr.write(reason + "\n");
  process.exit(2); // exit 2 => Claude Code blocks the tool call and reads stderr
}

function readStdinSync() {
  try {
    return readFileSync(0, "utf8");
  } catch {
    return "";
  }
}

function parseHookInput(raw) {
  if (!raw || !raw.trim()) return {};
  try {
    return JSON.parse(raw);
  } catch {
    return {};
  }
}

function stagedFiles() {
  const r = spawnSync("git", ["diff", "--cached", "--name-only"], {
    encoding: "utf8",
    cwd: process.cwd(),
  });
  if (r.status !== 0) return [];
  return String(r.stdout || "")
    .split(/\r?\n/)
    .map((s) => s.trim())
    .filter(Boolean);
}

const input = parseHookInput(readStdinSync());
const shellCmd = String(input?.tool_input?.command || input?.command || "");

// Only gate git commit / git push.
if (!/\bgit\s+commit\b|\bgit\s+push\b/i.test(shellCmd)) {
  allow();
}

const cwd = process.cwd();
const policy = loadPolicy(cwd);
if (!policy) {
  allow();
}

const staged = stagedFiles();
if (staged.length === 0) {
  allow();
}

const failures = checkArtifacts({ changedFiles: staged, cwd, policy });

if (failures.length > 0) {
  const details =
    failures.slice(0, 8).join("; ") +
    (failures.length > 8 ? `; ... and ${failures.length - 8} more` : "");
  block(
    `Sprint artifact policy FAILED — fix sprint docs/manifest before commit/push. ${details}`
  );
}

allow();
