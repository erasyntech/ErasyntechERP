import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);

/**
 * Load Next.js's own static-export RSC segment filename encoder so that
 * normalized filenames always match what the installed Next.js client router
 * requests at runtime.
 */
export function loadNextSegmentFilenameEncoder(baseDir) {
  const resolver = baseDir
    ? createRequire(path.join(baseDir, "package.json"))
    : require;
  const encodingModule = resolver(
    "next/dist/shared/lib/segment-cache/segment-value-encoding.js"
  );
  if (typeof encodingModule.convertSegmentPathToStaticExportFilename !== "function") {
    throw new Error(
      "Next.js segment-value-encoding module does not export convertSegmentPathToStaticExportFilename"
    );
  }
  return encodingModule.convertSegmentPathToStaticExportFilename;
}

/**
 * Compute the flat dot-separated RSC filename expected by Next.js's client
 * router from a nested relative path inside a route directory.
 *
 * Accepts either POSIX (`/`) or Windows (`\`) separators.
 * Example:
 *   "__next.!KHB1YmxpYyk\\portal\\__PAGE__.txt"
 *   -> "__next.!KHB1YmxpYyk.portal.__PAGE__.txt"
 */
export function toFlatRscFilename(relativePathFromRouteDir, encoder) {
  const posixRel = relativePathFromRouteDir.replace(/\\/g, "/");
  if (!posixRel.startsWith("__next.") || !posixRel.endsWith(".txt")) {
    throw new Error(
      `Expected nested RSC path matching "__next.*.txt", got: ${relativePathFromRouteDir}`
    );
  }
  const segmentPath = "/" + posixRel.slice("__next.".length, -".txt".length);
  return encoder(segmentPath);
}

function collectFilesRecursive(dir, rootDir = dir, results = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      collectFilesRecursive(fullPath, rootDir, results);
    } else if (entry.isFile()) {
      results.push({
        fullPath,
        relativePath: path.relative(rootDir, fullPath),
      });
    }
  }
  return results;
}

function removeEmptyDirsBottomUp(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      removeEmptyDirsBottomUp(path.join(dir, entry.name));
    }
  }
  if (fs.readdirSync(dir).length === 0) {
    fs.rmdirSync(dir);
  }
}

/**
 * Normalize Windows-generated nested `__next.*` RSC directories inside a
 * Next.js static export directory into the flat dot-separated filenames
 * expected by the Next.js client router.
 *
 * Fails loudly on filename collisions instead of silently overwriting files.
 */
export function normalizeStaticRscExports(outDir, options = {}) {
  const encoder =
    options.encoder ?? loadNextSegmentFilenameEncoder(options.resolveFromDir);

  if (!fs.existsSync(outDir)) {
    throw new Error(`Static export output directory does not exist: ${outDir}`);
  }

  const plannedMoves = [];
  const seenTargets = new Set();

  function walkRouteDirs(currentDir) {
    const entries = fs.readdirSync(currentDir, { withFileTypes: true });
    for (const entry of entries) {
      if (!entry.isDirectory()) continue;
      // Skip static asset chunks directory
      if (entry.name === "_next") continue;

      const fullPath = path.join(currentDir, entry.name);
      if (entry.name.startsWith("__next.")) {
        const files = collectFilesRecursive(fullPath, currentDir);
        for (const file of files) {
          const flatName = toFlatRscFilename(file.relativePath, encoder);
          const targetPath = path.join(currentDir, flatName);

          if (seenTargets.has(targetPath)) {
            throw new Error(
              `RSC filename collision detected: multiple files map to ${targetPath}`
            );
          }
          if (fs.existsSync(targetPath)) {
            throw new Error(
              `RSC filename collision detected: target already exists at ${targetPath} (from ${file.fullPath})`
            );
          }

          seenTargets.add(targetPath);
          plannedMoves.push({
            source: file.fullPath,
            target: targetPath,
            nextDir: fullPath,
          });
        }
      } else {
        walkRouteDirs(fullPath);
      }
    }
  }

  walkRouteDirs(outDir);

  const touchedDirs = new Set();
  for (const move of plannedMoves) {
    fs.renameSync(move.source, move.target);
    touchedDirs.add(move.nextDir);
  }

  for (const nextDir of touchedDirs) {
    if (fs.existsSync(nextDir)) {
      removeEmptyDirsBottomUp(nextDir);
      if (fs.existsSync(nextDir)) {
        throw new Error(
          `Expected nested RSC directory to be empty after normalization: ${nextDir}`
        );
      }
    }
  }

  return {
    moved: plannedMoves.length,
    mappings: plannedMoves.map(({ source, target }) => ({
      from: path.relative(outDir, source),
      to: path.relative(outDir, target),
    })),
  };
}
