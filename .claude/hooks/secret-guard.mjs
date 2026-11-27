#!/usr/bin/env node
/**
 * Claude Code hook: PreToolUse (matcher: Bash) — defense-in-depth against destructive
 * or secret-leaking shell commands, layered on top of settings.json `deny` rules.
 *
 * This is guardrails-as-code: even if a permission rule is missing or a model is
 * confused, these patterns are hard-blocked at the tool boundary.
 *
 * exit 0 = allow; exit 2 = BLOCK (stderr returned to Claude).
 */
import { readFileSync } from "fs";

function readStdinSync() {
  try {
    return readFileSync(0, "utf8");
  } catch {
    return "";
  }
}

function block(reason) {
  process.stderr.write(`[secret-guard] BLOCKED: ${reason}\n`);
  process.exit(2);
}

let input = {};
try {
  input = JSON.parse(readStdinSync() || "{}");
} catch {
  process.exit(0);
}

const cmd = String(input?.tool_input?.command || input?.command || "");
if (!cmd.trim()) process.exit(0);

/** Each rule: [test regex, human reason]. */
const DANGER = [
  [/\brm\s+-rf\s+(\/|~|\$HOME|\*)(\s|$)/, "recursive delete of root/home/glob"],
  [/\bgit\s+push\b[^\n]*--force\b/, "force push (rewrites shared history)"],
  [/\bgit\s+push\b[^\n]*\s-f\b/, "force push (-f)"],
  [/\bgit\s+reset\s+--hard\b[^\n]*origin\//, "hard reset onto a remote ref"],
  [/\bchmod\s+-R?\s*777\b/, "world-writable permissions"],
  [/\bcurl\b[^\n]*\|\s*(sh|bash)\b/, "piping a network download straight into a shell"],
  [/\bwget\b[^\n]*\|\s*(sh|bash)\b/, "piping a network download straight into a shell"],
  // Reader commands only (not echo); anchored to the file argument; excludes .env.example/.sample/.md etc.
  [/(?:^|[;&|]\s*)(?:cat|less|more|head|tail|bat|xxd)\s+(?:\S*\/)?\.env(?:\.(?:local|prod|production|dev|development|staging|test|secret|secrets))?(?:\s|$|[;&|])/, "reading a .env secret file"],
  [/(?:^|[;&|]\s*)(?:cat|less|more|head|tail|bat|xxd)\s+\S*(?:\.pem|\.key|\.p12|\.keystore|id_rsa)(?:\s|$|[;&|])/, "reading a private-key/secret file"],
  [/\b(AWS_SECRET_ACCESS_KEY|GCP_SA_KEY|PRIVATE_KEY)\s*=/, "inline secret assignment"],
  [/\bhistory\s+-c\b/, "clearing shell history (anti-audit)"],
];

for (const [re, reason] of DANGER) {
  if (re.test(cmd)) block(reason);
}

process.exit(0);
