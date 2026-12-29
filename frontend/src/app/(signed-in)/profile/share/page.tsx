import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { AppPage } from "@/components/app/app-page";
import { ShareForm } from "@/components/app/share-form";
import { api, requireMe, type Share } from "@/lib/api";
import { env } from "@/lib/env";

export const metadata: Metadata = { title: "Share your skill profile" };

export default async function SharePage() {
  const me = await requireMe("student");
  const share = await api<Share>("/me/share");
  if (!share.sheet) redirect("/profile");
  return (
    <AppPage
      name={me.full_name}
      title="Share your skill profile"
      intro="One page with your scores and the work behind them."
      area="student"
      back={{ label: "Profile", href: "/profile" }}
    >
      <ShareForm sheet={share.sheet} token={share.token} expiresAt={share.expires_at} chosen={share.chosen} siteUrl={env.siteUrl} />
    </AppPage>
  );
}
