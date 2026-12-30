import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { env } from "@/lib/env";
import { sessionCookie } from "@/lib/supabase";

/** Keeps people signed in by renewing the session before a page reads it. */
export async function proxy(request: NextRequest) {
  let response = NextResponse.next({ request });
  const supabase = createServerClient(env.supabaseUrl, env.supabaseKey, {
    cookieOptions: sessionCookie,
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll(list, headers) {
        for (const { name, value } of list) request.cookies.set(name, value);
        response = NextResponse.next({ request });
        for (const { name, value, options } of list) response.cookies.set(name, value, options);
        for (const [name, value] of Object.entries(headers)) response.headers.set(name, value);
      },
    },
  });
  await supabase.auth.getClaims();
  return response;
}

export const config = {
  matcher: [
    "/sign-in",
    "/sign-up",
    "/check-email",
    "/reset-password",
    "/welcome",
    "/home",
    "/profile/:path*",
    "/settings",
    "/jobs/:path*",
    "/opportunities",
    "/trends",
    "/roadmaps",
    "/quizzes/:path*",
    "/interviews",
    "/updates",
    "/company/:path*",
    "/admin/:path*",
    "/paused",
  ],
};
