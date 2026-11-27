/**
 * Shared artifact-policy checker (single source of truth).
 *
 * Used by ALL enforcement entry points so the gate behaves identically everywhere
 * and cannot be bypassed by committing outside Claude Code:
 *   - .claude/hooks/verify-artifacts.mjs   (Claude Code PreToolUse hook on Bash git commit|push)
 *   - tools/check-artifacts.mjs            (git pre-commit hook + CI entrypoint)
 *   - .github/workflows/artifact-policy.yml (CI)
 */
import { existsSync, readFileSync, statSync } from "fs";
import { join } from "path";

/**
 * Compile a policy pattern string into a RegExp, honoring a leading inline-flag group
 * like `(?i)` or `(?im)`. JavaScript's RegExp does NOT support inline `(?i)` syntax
 * (it throws), so the original engine silently skipped every case-insensitive pattern.
 * We extract the flags and pass them properly, so the gate actually enforces them.
 */
export function compileRe(reStr) {
  const m = /^\(\?([a-z]+)\)([\s\S]*)$/.exec(reStr);
  if (m) {
    const flags = m[1].replace(/[^gimsuy]/g, "");
    return new RegExp(m[2], flags);
  }
  return new RegExp(reStr);
}

export function loadPolicy(cwd) {
  const policyPath = join(cwd, ".claude/hooks/artifact-policy.json");
  if (!existsSync(policyPath)) return null;
  try {
    return JSON.parse(readFileSync(policyPath, "utf8"));
  } catch {
    return null;
  }
}

function sprintDirFromPath(filePath) {
  const m = String(filePath).replace(/\\/g, "/").match(/^(docs\/sprint\d+)\//);
  return m ? m[1] : "";
}

/**
 * Run the artifact policy against a set of changed file paths.
 * @param {{ changedFiles: string[], cwd: string, policy: object }} args
 * @returns {string[]} human-readable failure messages (empty == pass)
 */
export function checkArtifacts({ changedFiles, cwd, policy }) {
  const failures = [];
  if (!policy) return failures;

  const sprintRootPrefix = String(policy.sprintRootPrefix || "docs/sprint");
  const manifestFileName = String(policy.manifestFileName || "manifest.json");
  const requiredSprintSubfolders = Array.isArray(policy.requiredSprintSubfolders)
    ? policy.requiredSprintSubfolders
    : [];
  const minChars = Number(policy.markdownMinChars) || 200;
  const blockedRegexes = Array.isArray(policy.blockedPlaceholderRegexes)
    ? policy.blockedPlaceholderRegexes
    : [];
  const requiredRegexes = Array.isArray(policy.requiredContentRegexes)
    ? policy.requiredContentRegexes
    : [];
  const minimumRequiredMatches =
    typeof policy.minimumRequiredRegexMatches === "number"
      ? policy.minimumRequiredRegexMatches
      : 1;
  const canonicalDocPrefixes = Array.isArray(policy.canonicalDocPrefixes)
    ? policy.canonicalDocPrefixes
    : [];

  const normalized = (changedFiles || []).map((p) => p.replace(/\\/g, "/"));
  if (normalized.length === 0) return failures;

  /** @type {Set<string>} */
  const sprintDirSet = new Set();
  for (const path of normalized) {
    if (path.toLowerCase().startsWith(sprintRootPrefix.toLowerCase())) {
      const sd = sprintDirFromPath(path);
      if (sd) sprintDirSet.add(sd);
    }
  }

  // Canonical (non-sprint) artifact docs — commands save final output to roots like
  // docs/stories/, docs/implementation/, docs/quality/ in addition to the sprint mirror.
  const canonicalCandidates = [];
  for (const path of normalized) {
    if (!path.endsWith(".md")) continue;
    for (const prefix of canonicalDocPrefixes) {
      if (path.toLowerCase().startsWith(prefix.toLowerCase() + "/")) {
        canonicalCandidates.push(path);
        break;
      }
    }
  }

  if (sprintDirSet.size === 0 && canonicalCandidates.length === 0) return failures;

  const sprintDirs = [...sprintDirSet];
  const artifactCandidates = [];
  for (const path of normalized) {
    const sprintDir = sprintDirFromPath(path);
    if (!sprintDirSet.has(sprintDir) || !path.endsWith(".md")) continue;
    for (const sub of requiredSprintSubfolders) {
      const prefix = `${sprintDir}/${sub}/`;
      if (path.toLowerCase().startsWith(prefix.toLowerCase())) {
        artifactCandidates.push(path);
        break;
      }
    }
  }

  for (const sprintDir of sprintDirs) {
    const manifestRel = `${sprintDir}/${manifestFileName}`;
    const manifestFull = join(cwd, manifestRel);
    if (!existsSync(manifestFull)) {
      failures.push(`Sprint manifest missing: ${manifestRel}`);
      continue;
    }

    let manifest;
    try {
      manifest = JSON.parse(readFileSync(manifestFull, "utf8"));
    } catch {
      failures.push(`Manifest is not valid JSON: ${manifestRel}`);
      continue;
    }

    if (!Array.isArray(manifest.artifacts)) {
      failures.push(`Manifest missing 'artifacts' array: ${manifestRel}`);
      continue;
    }

    for (const entry of manifest.artifacts) {
      if (!entry || typeof entry !== "object") continue;
      const artifactPath = entry.path;
      if (artifactPath == null || String(artifactPath).trim() === "") {
        failures.push(`Manifest entry has empty path: ${manifestRel}`);
        continue;
      }
      const ap = String(artifactPath).replace(/\\/g, "/");
      const sdLower = sprintDir.toLowerCase();
      if (!ap.toLowerCase().startsWith(sdLower + "/")) {
        failures.push(`Manifest path must be under ${sprintDir}: ${ap}`);
        continue;
      }
      let inKnownArea = false;
      for (const sub of requiredSprintSubfolders) {
        if (ap.toLowerCase().startsWith(`${sprintDir}/${sub}/`.toLowerCase())) {
          inKnownArea = true;
          break;
        }
      }
      if (!inKnownArea) {
        failures.push(`Manifest artifact path is not in a known area folder: ${ap}`);
        continue;
      }
      const isPlanned = Boolean(entry.planned);
      const artifactFull = join(cwd, ap);
      if (!existsSync(artifactFull)) {
        if (!isPlanned) failures.push(`Manifest artifact does not exist: ${ap}`);
        continue;
      }
      const size = statSync(artifactFull).size;
      if (size <= 0) failures.push(`Manifest artifact is empty: ${ap}`);
    }
  }

  for (const docPath of artifactCandidates) {
    const fullPath = join(cwd, docPath);
    if (!existsSync(fullPath)) {
      failures.push(`Missing staged artifact doc: ${docPath}`);
      continue;
    }
    let content;
    try {
      content = readFileSync(fullPath, "utf8");
    } catch {
      failures.push(`Cannot read doc: ${docPath}`);
      continue;
    }
    const trimmed = content.trim();
    if (trimmed.length < minChars) {
      failures.push(`Doc too small or empty (<${minChars} chars): ${docPath}`);
      continue;
    }

    for (const reStr of blockedRegexes) {
      try {
        if (compileRe(reStr).test(content)) {
          failures.push(`Placeholder pattern '${reStr}' found in ${docPath}`);
        }
      } catch {
        /* skip invalid regex in policy */
      }
    }

    let requiredMatchCount = 0;
    for (const reStr of requiredRegexes) {
      try {
        if (compileRe(reStr).test(content)) requiredMatchCount++;
      } catch {
        /* skip */
      }
    }
    if (requiredMatchCount < minimumRequiredMatches) {
      failures.push(
        `Required content markers insufficient in ${docPath} (matched ${requiredMatchCount}/${minimumRequiredMatches})`
      );
    }
  }

  // Canonical artifact roots: enforce only the universally-safe checks (empty-stub +
  // placeholder leaks). Sprint-shaped required markers are intentionally not applied here.
  for (const docPath of canonicalCandidates) {
    const fullPath = join(cwd, docPath);
    if (!existsSync(fullPath)) continue; // staged deletion/rename — do not block
    let content;
    try {
      content = readFileSync(fullPath, "utf8");
    } catch {
      failures.push(`Cannot read doc: ${docPath}`);
      continue;
    }
    if (content.trim().length < minChars) {
      failures.push(`Doc too small or empty (<${minChars} chars): ${docPath}`);
      continue;
    }
    for (const reStr of blockedRegexes) {
      try {
        if (compileRe(reStr).test(content)) {
          failures.push(`Placeholder pattern '${reStr}' found in ${docPath}`);
        }
      } catch {
        /* skip invalid regex in policy */
      }
    }
  }

  return failures;
}
