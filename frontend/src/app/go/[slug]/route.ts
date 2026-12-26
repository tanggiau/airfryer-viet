import { NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest, context: { params: Promise<{ slug: string }> }) {
  const { slug } = await context.params;
  const searchParams = request.nextUrl.searchParams;
  const pos = searchParams.get("pos") || "web_cta";
  const sub_id = searchParams.get("sub_id") || "";
  const utm_source = searchParams.get("utm_source") || "";
  const utm_medium = searchParams.get("utm_medium") || "";
  const utm_campaign = searchParams.get("utm_campaign") || "";

  const backendBase = process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8000";

  try {
    const resp = await fetch(`${backendBase}/api/v1/public/go/${encodeURIComponent(slug)}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "User-Agent": request.headers.get("user-agent") || "",
        "X-Forwarded-For": request.headers.get("x-forwarded-for") || "127.0.0.1",
      },
      body: JSON.stringify({
        referrer: request.headers.get("referer") || "",
        cta_position: pos,
        utm_source,
        utm_medium,
        utm_campaign,
        sub_id,
      }),
      cache: "no-store",
    });

    if (resp.ok) {
      const data = (await resp.json()) as { redirect_url: string };
      if (data.redirect_url) {
        return NextResponse.redirect(data.redirect_url, {
          status: 302,
          headers: {
            "Cache-Control": "no-store, max-age=0",
            "X-Robots-Tag": "noindex, nofollow",
          },
        });
      }
    }
  } catch {
    /* fallback below */
  }

  return NextResponse.redirect(new URL(`/san-pham/${encodeURIComponent(slug)}`, request.url), { status: 302 });
}
