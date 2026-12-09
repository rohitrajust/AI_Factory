#!/usr/bin/env node
/**
 * Claude Code hook: PreToolUse (matcher: Bash) — mechanical gate for /retrofit-branch (rule 29).
 *
 * Looks at the newest `artifacts/retrofit/*-plan.md` in the repo a git command would run in:
 *   - plan status Proposed (default when the status cell is unfilled) → block every command that
 *     changes a working tree, index, branch or history. The target stays untouched until Approved.
 *   - plan status Proposed or Approved (a retrofit in flight) → block `git push`.
 *   - Applied, Rejected, or no plan → no restriction from this hook.
 *
 * `cd <dir> && git ...` and `git -C <dir> ...` are resolved, so a rehearsal in a throwaway clone is
 * judged by that clone, not by the target. A path built from a shell variable cannot be resolved and
 * is judged by the session's working directory; use literal paths or `retrofit.py rehearse`.
 *
 * Limits, by design: this hook sees only the command line. Git run inside a script is not visible
 * here; `retrofit.py` enforces the same gate itself. An agent that edits the plan's status line is
 * caught by the plan hash recorded at presentation, checked in `retrofit.py`, not by this hook.
 *
 * exit 0 = allow; exit 2 = BLOCK (stderr returned to Claude).
 */
import { execFileSync } from "child_process";
import { readFileSync, readdirSync, statSync, existsSync } from "fs";
import { isAbsolute, join, resolve } from "path";

const MUTATING = new Set([
  "cherry-pick", "merge", "commit", "restore", "reset", "mv", "add", "rm", "checkout", "switch",
  "rebase", "revert", "stash", "apply", "am", "clean", "pull",
]);
const BRANCH_WRITE_FLAGS = new Set(["-d", "-D", "-m", "-M", "-c", "-C", "-f", "--delete", "--move", "--copy", "--force",
  "-u", "--set-upstream-to", "--unset-upstream"]);

function block(reason) {
  process.stderr.write(`[retrofit-guard] BLOCKED: ${reason}\n`);
  process.exit(2);
}

function tokenize(segment) {
  const tokens = [];
  const re = /"([^"]*)"|'([^']*)'|(\S+)/g;
  let m;
  while ((m = re.exec(segment)) !== null) tokens.push(m[1] ?? m[2] ?? m[3]);
  return tokens;
}

function unresolvable(p) {
  return /[$`]/.test(p) || p.startsWith("~");
}

function repoTop(dir) {
  try {
    return execFileSync("git", ["-C", dir, "rev-parse", "--show-toplevel"], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
  } catch {
    return null;
  }
}

/** Newest plan in the repo → "Proposed" | "Approved" | "Applied" | "Rejected" | null. */
function planStatus(top) {
  const dir = join(top, "artifacts", "retrofit");
  if (!existsSync(dir)) return null;
  let newest = null;
  for (const name of readdirSync(dir)) {
    if (!name.endsWith("-plan.md")) continue;
    const mtime = statSync(join(dir, name)).mtimeMs;
    if (!newest || mtime > newest.mtime) newest = { name, mtime };
  }
  if (!newest) return null;
  const text = readFileSync(join(dir, newest.name), "utf8");
  const cell = text.match(/^\|\s*\*\*Status\*\*\s*\|\s*([^|]*)\|/m);
  if (!cell || cell[1].includes("/")) return "Proposed";
  const word = cell[1].match(/\s*([A-Za-z]+)/);
  return word ? word[1] : "Proposed";
}

function gitSubcommand(tokens) {
  // tokens[0] is "git". Returns { sub, args, dirs } where dirs are -C arguments in order.
  const dirs = [];
  let i = 1;
  while (i < tokens.length && tokens[i].startsWith("-")) {
    if (tokens[i] === "-C" && i + 1 < tokens.length) { dirs.push(tokens[i + 1]); i += 2; }
    else if ((tokens[i] === "-c" || tokens[i] === "--git-dir" || tokens[i] === "--work-tree") && i + 1 < tokens.length) i += 2;
    else i += 1;
  }
  return { sub: tokens[i] ?? "", args: tokens.slice(i + 1), dirs };
}

function isMutating(sub, args) {
  if (MUTATING.has(sub)) return true;
  if (sub === "branch") {
    const writes = args.some((a) => BRANCH_WRITE_FLAGS.has(a) || /^--(set-upstream-to|delete|move|copy)=/.test(a));
    const listing = args.some((a) => ["--list", "-l", "-a", "-r", "-v", "-vv", "--show-current", "--contains", "--merged", "--no-merged"].includes(a));
    const creates = args.some((a) => !a.startsWith("-")) && !listing;
    return writes || creates;
  }
  return false;
}

let input = {};
try {
  input = JSON.parse(readFileSync(0, "utf8") || "{}");
} catch {
  process.exit(0);
}
const cmd = String(input?.tool_input?.command || input?.command || "");
if (!cmd.trim()) process.exit(0);

const sessionDir = input?.cwd || process.cwd();
let current = sessionDir;
let currentKnown = true;

for (const raw of cmd.split(/&&|\|\||;|\||\n/)) {
  const tokens = tokenize(raw.trim());
  while (tokens.length && /^\w+=/.test(tokens[0])) tokens.shift();
  if (!tokens.length) continue;

  if (tokens[0] === "cd" && tokens[1]) {
    if (unresolvable(tokens[1])) currentKnown = false;
    else { current = isAbsolute(tokens[1]) ? tokens[1] : resolve(current, tokens[1]); currentKnown = true; }
    continue;
  }
  if (tokens[0] !== "git") continue;

  const { sub, args, dirs } = gitSubcommand(tokens);
  const push = sub === "push";
  if (!push && !isMutating(sub, args)) continue;

  let dir = currentKnown ? current : sessionDir;
  for (const d of dirs) {
    if (unresolvable(d)) { dir = sessionDir; break; }
    dir = isAbsolute(d) ? d : resolve(dir, d);
  }
  const top = repoTop(dir);
  if (!top) continue;
  const status = planStatus(top);
  if (!status) continue;

  if (status === "Proposed") {
    block(`'git ${sub}' would change ${top} while its retrofit plan is Proposed — Pending Approval. ` +
      "The target stays untouched until a human sets the plan to Approved (rule 29). " +
      "For a rehearsal use `retrofit.py rehearse`, or a literal-path clone outside the checkout.");
  }
  if (push && status === "Approved") {
    block(`'git push' while the retrofit plan in ${top} is Approved but not yet Applied. /retrofit-branch never pushes (rule 29).`);
  }
}
process.exit(0);
