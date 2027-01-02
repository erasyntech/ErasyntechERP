import fs from "node:fs";
import path from "node:path";
import { execSync } from "node:child_process";
import { normalizeStaticRscExports } from "./normalize-static-rsc.mjs";

const frontendDir = path.resolve(import.meta.dirname, "..");
const stageDir = path.join(frontendDir, ".static-stage");
const outDir = path.join(frontendDir, "out");

if (fs.existsSync(outDir)) {
  throw new Error(
    `Refusing to overwrite existing output directory: ${outDir}. Move or remove it first.`
  );
}

function safeCleanStage() {
  if (path.basename(stageDir) !== ".static-stage") {
    throw new Error(`Unsafe stageDir path: ${stageDir}`);
  }
  if (fs.existsSync(stageDir)) {
    fs.rmSync(stageDir, { recursive: true, force: true });
  }
}

function copyFiltered(src, dest) {
  if (!fs.existsSync(src)) return;
  const base = path.basename(src);
  if (base.startsWith(".env") || base === "node_modules" || base === ".git") {
    return;
  }
  const stat = fs.lstatSync(src);
  if (stat.isDirectory()) {
    fs.mkdirSync(dest, { recursive: true });
    for (const entry of fs.readdirSync(src)) {
      copyFiltered(path.join(src, entry), path.join(dest, entry));
    }
  } else {
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(src, dest);
  }
}

safeCleanStage();
fs.mkdirSync(stageDir, { recursive: true });

try {
  for (const file of ["package.json", "tsconfig.json", "postcss.config.mjs", "next.config.ts"]) {
    copyFiltered(path.join(frontendDir, file), path.join(stageDir, file));
  }

  for (const dir of ["src/components", "src/lib", "src/i18n", "src/types"]) {
    copyFiltered(path.join(frontendDir, dir), path.join(stageDir, dir));
  }

  for (const appFile of [
    "src/app/layout.tsx",
    "src/app/globals.css",
    "src/app/page.tsx",
    "src/app/sitemap.ts",
    "src/app/robots.ts",
    "src/app/(public)/layout.tsx",
    "src/app/(public)/marketplace/layout.tsx",
    "src/app/(public)/marketplace/page.tsx",
  ]) {
    copyFiltered(path.join(frontendDir, appFile), path.join(stageDir, appFile));
  }

  for (const pubDir of ["about", "marketplace", "products", "contact", "pricing", "onboarding", "privacy", "terms"]) {
    copyFiltered(
      path.join(frontendDir, "src/app/(public)", pubDir),
      path.join(stageDir, "src/app/(public)", pubDir)
    );
  }

  // Existing Erasyntech authentication (client-side BFF auth, static-export compatible)
  copyFiltered(
    path.join(frontendDir, "src/app/(auth)/login"),
    path.join(stageDir, "src/app/(auth)/login")
  );
  copyFiltered(
    path.join(frontendDir, "src/app/invite"),
    path.join(stageDir, "src/app/invite")
  );

  // CMS 2.0 admin (all 16 module routes). These pages are client-guarded
  // (CmsModuleRoute verifies the BFF session client-side), so they are
  // static-export compatible; the Super Admin /admin SSR page is not staged.
  copyFiltered(
    path.join(frontendDir, "src/app/(admin)/admin/cms"),
    path.join(stageDir, "src/app/(admin)/admin/cms")
  );

  // Authenticated app shell, /erp dashboard (post-login target), and Inqilab workspace.
  // Exclude dynamic assets/[id] segment from static export; assets/detail?id=<id> handles it.
  copyFiltered(
    path.join(frontendDir, "src/app/(app)/layout.tsx"),
    path.join(stageDir, "src/app/(app)/layout.tsx")
  );
  copyFiltered(
    path.join(frontendDir, "src/app/(app)/erp"),
    path.join(stageDir, "src/app/(app)/erp")
  );
  copyFiltered(
    path.join(frontendDir, "src/app/(app)/[module]"),
    path.join(stageDir, "src/app/(app)/[module]")
  );
  copyFiltered(
    path.join(frontendDir, "src/app/(app)/workspace/inqilab"),
    path.join(stageDir, "src/app/(app)/workspace/inqilab")
  );
  const dynamicAssetDir = path.join(
    stageDir,
    "src/app/(app)/workspace/inqilab/assets/[id]"
  );
  if (fs.existsSync(dynamicAssetDir)) {
    fs.rmSync(dynamicAssetDir, { recursive: true, force: true });
  }

  // Keep unrelated unimplemented routes as ComingSoonPage.
  // /login and /erp are now genuinely exported above.
  for (const route of ["portal", "register"]) {
    const routeDir = path.join(stageDir, "src/app/(public)", route);
    fs.mkdirSync(routeDir, { recursive: true });
    fs.writeFileSync(
      path.join(routeDir, "page.tsx"),
      `import { ComingSoonPage } from "@/components/public/ComingSoonPage";\n\nexport default function Page() {\n  return <ComingSoonPage variant="${route}" />;\n}\n`,
      "utf8"
    );
  }

  // Honest Coming Soon page for /forgot-password in static export (no BFF attached).
  const forgotDir = path.join(stageDir, "src/app/(public)", "forgot-password");
  fs.mkdirSync(forgotDir, { recursive: true });
  fs.writeFileSync(
    path.join(forgotDir, "page.tsx"),
    `import Link from "next/link";\n\nexport default function Page() {\n  return (\n    <div className="mx-auto max-w-xl space-y-4 px-4 py-16 text-center">\n      <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Password Reset — Coming Soon</h1>\n      <p className="text-sm text-slate-600 dark:text-slate-400">\n        Self-service password recovery is not available in this static preview. For assistance, email info.erasyntech@gmail.com.\n      </p>\n      <Link href="/contact" className="inline-block text-sm font-medium text-teal-700 hover:underline dark:text-teal-400">\n        Contact Us\n      </Link>\n    </div>\n  );\n}\n`,
    "utf8"
  );

  // Public CMS delivery shells for static hosting: /en and /bn index pages
  // render a client component that loads the published revision from the
  // public BFF API (via the Pages Functions proxy). The SSR deployment
  // keeps using the repo's [..slug] server pages untouched.
  for (const loc of ["en", "bn"]) {
    const dir = path.join(stageDir, "src/app/(public)", loc);
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(
      path.join(dir, "page.tsx"),
      `import { PublicCmsDelivery } from "@/components/cms/PublicCmsDelivery";\n\nexport default function Page() {\n  return <PublicCmsDelivery urlLocale="${loc}" />;\n}\n`,
      "utf8"
    );
  }
  // Marketplace detail: staged client shell (CMS-first, demo catalogue
  // fallback) with static params from the built-in catalogue slugs.
  const detailStageDir = path.join(stageDir, "src/app/(public)", "marketplace", "[slug]");
  fs.mkdirSync(detailStageDir, { recursive: true });
  copyFiltered(
    path.join(frontendDir, "src/app/(public)/marketplace/[slug]/MarketplaceDetail.tsx"),
    path.join(detailStageDir, "MarketplaceDetail.tsx")
  );
  fs.writeFileSync(
    path.join(detailStageDir, "page.tsx"),
    `import { MARKETPLACE_MODULES } from "@/lib/demo-data";\nimport { MarketplaceCmsDetail } from "@/components/cms/MarketplaceCmsDetail";\n\nexport function generateStaticParams() {\n  return MARKETPLACE_MODULES.map((mod) => ({ slug: mod.slug }));\n}\n\nexport default async function Page({ params }: { params: Promise<{ slug: string }> }) {\n  const { slug } = await params;\n  return <MarketplaceCmsDetail slug={slug} />;\n}\n`,
    "utf8"
  );

  const previewStageDir = path.join(stageDir, "src/app/(public)", "preview");
  fs.mkdirSync(previewStageDir, { recursive: true });
  fs.writeFileSync(
    path.join(previewStageDir, "page.tsx"),
    `import { PublicPreviewClient } from "@/components/cms/PublicPreviewClient";\n\nexport default function Page() {\n  return <PublicPreviewClient />;\n}\n`,
    "utf8"
  );

  const nmDir = path.join(frontendDir, "node_modules");
  const nextBin = path.join(nmDir, "next", "dist", "bin", "next");

  execSync(`"${process.execPath}" "${nextBin}" build`, {
    cwd: stageDir,
    stdio: "inherit",
    env: {
      ...process.env,
      NEXT_STATIC_EXPORT: "true",
      NODE_PATH: nmDir,
    },
  });

  const stageOut = path.join(stageDir, "out");
  if (!fs.existsSync(stageOut)) {
    throw new Error("Static export did not produce .static-stage/out");
  }
  const rscResult = normalizeStaticRscExports(stageOut, {
    resolveFromDir: frontendDir,
  });
  console.log(
    `[build-static] Normalized ${rscResult.moved} nested RSC segment file(s) to flat filenames.`
  );
  fs.renameSync(stageOut, outDir);

  // Locale rewrites: subpaths under /en and /bn are served by the client
  // delivery shell (which reads the slug from the URL and loads the
  // published CMS revision from the public API).
  const redirectsPath = path.join(outDir, "_redirects");
  const localeRedirects = "/en/* /en.html 200\n/bn/* /bn.html 200\n";
  if (fs.existsSync(redirectsPath)) {
    fs.appendFileSync(redirectsPath, localeRedirects);
  } else {
    fs.writeFileSync(redirectsPath, localeRedirects);
  }
} finally {
  safeCleanStage();
}
