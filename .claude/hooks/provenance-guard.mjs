#!/usr/bin/env node
/**
 * Claude Code hook: PostToolUse (matcher: Write|Edit|MultiEdit) — provenance / anti-invention gate.
 *
 * Enforces Prime Directive #1 (CLAUDE.md): behavioral artifacts may not ship invented
 * semantics. This is the deterministic backstop for rule 22 (behavior-provenance).
 *
 * Scope: only behavioral SDLC artifacts under docs/ (stories, userstory, implementation, plans).
 * It never touches source code, the build harness, or non-behavioral docs.
 *
 * Behavior:
 *   - HARD BLOCK (exit 2) when a doc that declares readiness still carries an OPEN provenance
 *     gap (unapproved ASSUMPTION, NEEDS_INPUT, or an explicit <INVENTED> marker). stderr is
 *     returned to Claude so it can fix or route to a human gate.
 *   - ADVISORY (exit 0 + stdout note) when a doc contains behavioral language but has no
 *     Traceability / Source / Provenance section — a nudge, not a block.
 */
import { readFileSync, existsSync } from "fs";

function readStdinSync() {
  try {
    return readFileSync(0, "utf8");
  } catch {
    return "";
  }
}

let input = {};
try {
  input = JSON.parse(readStdinSync() || "{}");
} catch {
  process.exit(0);
}

const filePath = String(input?.tool_input?.file_path || input?.tool_input?.path || "");
const rel = filePath.replace(/\\/g, "/");

// Only guard behavioral artifacts under docs/. Skip everything else.
const inScope =
  /\/docs\/(sprint\d+\/userstory|stories|implementation|specs|bounded-context)\//.test(rel) ||
  /\/\.claude\/plans\//.test(rel) ||
  /\/artifacts\/brd\//.test(rel);
const isMarkdown = rel.toLowerCase().endsWith(".md");
if (!inScope || !isMarkdown || !existsSync(filePath)) process.exit(0);

let content = "";
try {
  content = readFileSync(filePath, "utf8");
} catch {
  process.exit(0);
}

const declaresReady = /(?:^|\n)[^\n]*\bstatus\b[^\n]*\bready\b/i.test(content);
const openGap =
  /<INVENTED>/i.test(content) ||
  /\bNEEDS_INPUT\b/i.test(content) ||
  /ASSUMPTION-\w+[^\n]*\((?:open|unapproved|pending)\)/i.test(content) ||
  /(?:^|\n)\|[^\n]*\bOpen\b[^\n]*\|/i.test(content); // an Open row in a gap-register table

if (declaresReady && openGap) {
  process.stderr.write(
    "[provenance-guard] BLOCKED: this artifact is marked Ready but still contains OPEN " +
      "provenance gaps (unapproved ASSUMPTION / NEEDS_INPUT / <INVENTED> / Open gap-register row). " +
      "Per CLAUDE.md Prime Directive #1, cite the source or route the assumption to a human gate " +
      "before declaring Ready.\n"
  );
  process.exit(2);
}

// Advisory: behavioral language but no provenance section.
const hasBehavior =
  /```gherkin/i.test(content) ||
  /\b(Given|When|Then)\b/.test(content) ||
  /\bthe system (shall|must|will)\b/i.test(content);
const hasProvenance = /\b(Traceability|Provenance|Source(?:s)?|Business rule)\b/i.test(content);
if (hasBehavior && !hasProvenance) {
  process.stdout.write(
    "[provenance-guard] NOTE: behavioral statements found without a Traceability/Source section. " +
      "Add citations (business-rule ID, UX/Figma spec, or API contract) so behavior is auditable.\n"
  );
}

process.exit(0);
