import { redirect } from "next/navigation";
import type { NextRequest } from "next/server";
import { finishSignIn } from "@/lib/finish-sign-in";
import { clearNote, readNote } from "@/lib/sign-up-cookie";
import { createSupabase } from "@/lib/supabase";

/** Where GitHub, Google and the links in our emails bring people back to. */
export async function GET(request: NextRequest) {
  const params = request.nextUrl.searchParams;
  const supabase = await createSupabase();
  const code = params.get("code");

  if (code) {
    const { data, error } = await supabase.auth.exchangeCodeForSession(code);
    if (!error) {
      if ((await readNote()).resetPassword) redirect("/reset-password");
      redirect(await finishSignIn(data.user));
    }
    // Usually an email link opened in another browser. The address is confirmed by now.
    redirect("/sign-in?notice=confirmed");
  }

  // Someone who was only connecting GitHub is still signed in, so keep them there.
  const { data } = await supabase.auth.getClaims();
  if (data) {
    redirect(params.get("error_code") === "identity_already_exists" ? "/profile?notice=github-taken" : "/profile?notice=github-failed");
  }
  await clearNote();
  redirect(params.get("error_code") === "otp_expired" ? "/sign-in?notice=expired" : "/sign-in?notice=failed");
}
