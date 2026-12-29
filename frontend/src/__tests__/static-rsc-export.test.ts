import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import {
  loadNextSegmentFilenameEncoder,
  normalizeStaticRscExports,
  toFlatRscFilename,
} from "../../scripts/normalize-static-rsc.mjs";
import { generateStaticParams as generateModuleStaticParams } from "../app/(app)/[module]/page";

const tempDirs: string[] = [];

function createTempOutDir(): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "erasyntech-rsc-test-"));
  tempDirs.push(dir);
  return dir;
}

function writeFile(filePath: string, content = "RSC payload"): void {
  fs.mkdirSync(path.dirname(filePath), { recursive: true });
  fs.writeFileSync(filePath, content, "utf8");
}

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir && fs.existsSync(dir)) {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  }
});

describe("static RSC export normalization", () => {
  const encoder = loadNextSegmentFilenameEncoder(
    path.resolve(import.meta.dirname, "../..")
  );

  it("normalizes both Windows backslash and POSIX slash segment paths identically", () => {
    const winRel = "__next.!KHB1YmxpYyk\\portal\\__PAGE__.txt";
    const posixRel = "__next.!KHB1YmxpYyk/portal/__PAGE__.txt";

    expect(toFlatRscFilename(winRel, encoder)).toBe(
      "__next.!KHB1YmxpYyk.portal.__PAGE__.txt"
    );
    expect(toFlatRscFilename(posixRel, encoder)).toBe(
      "__next.!KHB1YmxpYyk.portal.__PAGE__.txt"
    );
  });

  it("flattens nested __next.* directories at multiple depths and removes empty dirs", () => {
    const outDir = createTempOutDir();

    // Root-level files must remain untouched
    writeFile(path.join(outDir, "index.html"), "<html></html>");
    writeFile(path.join(outDir, "__next._tree.txt"), "root-tree");
    writeFile(path.join(outDir, "__next.__PAGE__.txt"), "root-page");

    // Static chunks directory must remain untouched
    writeFile(
      path.join(outDir, "_next/static/chunks/app.js"),
      "console.log('ok')"
    );

    // 1-level nested route (e.g. /portal)
    writeFile(
      path.join(outDir, "portal/__next.!KHB1YmxpYyk/portal/__PAGE__.txt"),
      "portal-rsc"
    );
    writeFile(path.join(outDir, "portal/__next._tree.txt"), "portal-tree");

    // 1-level dynamic module route (e.g. /organization)
    writeFile(
      path.join(
        outDir,
        "organization/__next.!KGFwcCk/$d$module/__PAGE__.txt"
      ),
      "org-rsc"
    );

    // Deep nested route (e.g. /workspace/inqilab/assets/detail)
    writeFile(
      path.join(
        outDir,
        "workspace/inqilab/assets/detail/__next.!KGFwcCk/workspace/inqilab/assets/detail/__PAGE__.txt"
      ),
      "detail-rsc"
    );

    const result = normalizeStaticRscExports(outDir, { encoder });
    expect(result.moved).toBe(3);

    // Root files untouched
    expect(fs.readFileSync(path.join(outDir, "__next._tree.txt"), "utf8")).toBe(
      "root-tree"
    );
    expect(
      fs.readFileSync(path.join(outDir, "__next.__PAGE__.txt"), "utf8")
    ).toBe("root-page");

    // Static chunks untouched
    expect(
      fs.existsSync(path.join(outDir, "_next/static/chunks/app.js"))
    ).toBe(true);

    // Flattened files exist with exact content
    expect(
      fs.readFileSync(
        path.join(outDir, "portal/__next.!KHB1YmxpYyk.portal.__PAGE__.txt"),
        "utf8"
      )
    ).toBe("portal-rsc");
    expect(
      fs.existsSync(path.join(outDir, "portal/__next.!KHB1YmxpYyk"))
    ).toBe(false);

    expect(
      fs.readFileSync(
        path.join(
          outDir,
          "organization/__next.!KGFwcCk.$d$module.__PAGE__.txt"
        ),
        "utf8"
      )
    ).toBe("org-rsc");

    expect(
      fs.readFileSync(
        path.join(
          outDir,
          "workspace/inqilab/assets/detail/__next.!KGFwcCk.workspace.inqilab.assets.detail.__PAGE__.txt"
        ),
        "utf8"
      )
    ).toBe("detail-rsc");
    expect(
      fs.existsSync(
        path.join(outDir, "workspace/inqilab/assets/detail/__next.!KGFwcCk")
      )
    ).toBe(false);
  });

  it("is a no-op when Linux/macOS export already contains flat RSC filenames", () => {
    const outDir = createTempOutDir();
    writeFile(
      path.join(outDir, "portal/__next.!KHB1YmxpYyk.portal.__PAGE__.txt"),
      "already-flat"
    );

    const result = normalizeStaticRscExports(outDir, { encoder });
    expect(result.moved).toBe(0);
    expect(
      fs.readFileSync(
        path.join(outDir, "portal/__next.!KHB1YmxpYyk.portal.__PAGE__.txt"),
        "utf8"
      )
    ).toBe("already-flat");
  });

  it("fails loudly on filename collision instead of silently overwriting", () => {
    const outDir = createTempOutDir();
    writeFile(
      path.join(outDir, "portal/__next.!KHB1YmxpYyk.portal.__PAGE__.txt"),
      "existing-flat"
    );
    writeFile(
      path.join(outDir, "portal/__next.!KHB1YmxpYyk/portal/__PAGE__.txt"),
      "colliding-nested"
    );

    expect(() => normalizeStaticRscExports(outDir, { encoder })).toThrow(
      /collision/i
    );
  });

  it("includes organization, accounting, and sales in [module] generateStaticParams", () => {
    const slugs = generateModuleStaticParams().map((entry) => entry.module);
    expect(slugs).toContain("organization");
    expect(slugs).toContain("accounting");
    expect(slugs).toContain("sales");
    expect(slugs.length).toBe(11);
  });
});
