import { timingSafeEqual } from "node:crypto";
import { revalidateTag } from "next/cache";
import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

export async function POST(request: NextRequest) {
  const expected = process.env.CMS_REVALIDATE_SECRET || "";
  const provided = request.headers.get("x-revalidate-secret") || "";

  if (!expected || expected.length !== provided.length) {
    return NextResponse.json({ detail: "Unauthorized" }, { status: 401 });
  }
  const match = timingSafeEqual(
    Buffer.from(expected, "utf8"),
    Buffer.from(provided, "utf8")
  );
  if (!match) {
    return NextResponse.json({ detail: "Unauthorized" }, { status: 401 });
  }

  let body: { tags?: string[] } = {};
  try {
    body = (await request.json()) as { tags?: string[] };
  } catch {
    return NextResponse.json({ detail: "Invalid JSON payload" }, { status: 400 });
  }

  const tags = Array.isArray(body.tags) ? body.tags : [];
  for (const tag of tags) {
    if (typeof tag === "string" && tag.trim()) {
      revalidateTag(tag.trim(), "max");
    }
  }

  return NextResponse.json({ revalidated: true, tags });
}
