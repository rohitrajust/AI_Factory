#!/usr/bin/env node
/**
 * Claude Code UserPromptSubmit — scaffold sprint folders for this factory's
 * public commands (implement-*, generate-user-story/brd, plan-*, validate-*).
 * stdin JSON { prompt }; exit 0; optional additionalContext.
 */
import { existsSync, mkdirSync, writeFileSync, readFileSync } from "fs";
import { join } from "path";
import { spawnSync } from "child_process";

function allow(message = "") {
  if (message) {
    process.stdout.write(
      JSON.stringify({
        hookSpecificOutput: {
          hookEventName: "UserPromptSubmit",
          additionalContext: `[scaffold] ${message}`,
        },
      })
    );
  }
  process.exit(0);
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

function sprintNumberFromText(text) {
  if (!text) return 0;
  const m = text.match(/sprint\s*(\d+)/i) || text.match(/sprint(\d+)/i);
  return m ? parseInt(m[1], 10) : 0;
}

function gitBranch() {
  const r = spawnSync("git", ["rev-parse", "--abbrev-ref", "HEAD"], {
    encoding: "utf8",
    cwd: process.cwd(),
  });
  if (r.status !== 0 || !r.stdout) return "";
  return String(r.stdout).trim();
}

function ensure(dir) {
  mkdirSync(dir, { recursive: true });
  const gk = join(dir, ".gitkeep");
  if (!existsSync(gk)) writeFileSync(gk, "\n", "utf8");
}

function ensureSprint(sprintNumber, areas) {
  const sprintRoot = join(process.cwd(), `docs/sprint${sprintNumber}`);
  mkdirSync(sprintRoot, { recursive: true });
  const manifestPath = join(sprintRoot, "manifest.json");
  if (!existsSync(manifestPath)) {
    writeFileSync(
      manifestPath,
      JSON.stringify({ sprint_id: `sprint${sprintNumber}`, artifacts: [] }, null, 2) + "\n",
      "utf8"
    );
  }
  for (const area of areas) {
    ensure(join(sprintRoot, area));
  }
  ensure(join(process.cwd(), ".claude", "plans", `sprint${sprintNumber}`));
}

const COMMAND_TO_AREA = {
  "/implement-api": "backend",
  "/implement-ui": "frontend",
  "/expand-test-coverage": "tests",
  "/generate-user-story": "userstory",
  "/generate-brd": "userstory",
  "/plan-governed-stories": "userstory",
  "/plan-sprint": "userstory",
  "/plan-bounded-context": "userstory",
  "/validate-api-endpoints": "api-validation",
  "/validate-kpi-metrics": "kpi-validations",
  "/figma-to-nextjs": "frontend",
  "/ingest-figma-sketch": "frontend",
  "/fix-issue": "backend",
  "/prepare-cutover": "database",
};

const input = parseHookInput(readStdinSync());
let submittedText = "";
for (const key of ["prompt", "text", "message", "input"]) {
  const v = input[key];
  if (v != null && String(v).trim() !== "") {
    submittedText = String(v);
    break;
  }
}
if (!submittedText.trim()) allow();

const areas = new Set();
for (const [cmd, area] of Object.entries(COMMAND_TO_AREA)) {
  if (submittedText.includes(cmd)) areas.add(area);
}

ensure(join(process.cwd(), "artifacts/audit"));
ensure(join(process.cwd(), "docs/harness"));

if (areas.size === 0) allow();

let sprintNumber = sprintNumberFromText(submittedText);
if (sprintNumber <= 0) sprintNumber = sprintNumberFromText(gitBranch());
if (sprintNumber <= 0) {
  const envN = process.env.SPRINT_NUMBER;
  if (envN && /^\d+$/.test(envN)) sprintNumber = parseInt(envN, 10);
}
if (sprintNumber <= 0) {
  allow("No sprint number found. Set SPRINT_NUMBER or include sprintN in the prompt.");
}

ensureSprint(sprintNumber, [...areas]);
if (submittedText.includes("/validate-api-endpoints")) {
  ensure(join(process.cwd(), "docs/quality/api-validation"));
}
if (submittedText.includes("/validate-kpi-metrics")) {
  ensure(join(process.cwd(), "docs/quality/kpi-validations"));
}

allow(`Sprint artifacts scaffolded for sprint${sprintNumber}: ${[...areas].sort().join(", ")}.`);
