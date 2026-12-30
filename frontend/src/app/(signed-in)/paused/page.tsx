import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { AppPage } from "@/components/app/app-page";
import { getMe, HOME } from "@/lib/api";

export const metadata: Metadata = { title: "Account paused" };

export default async function PausedPage() {
  const me = await getMe();
  if (!me) redirect("/sign-in");
  if (!me.paused) redirect(me.role ? HOME[me.role] : "/welcome");
  return (
    <AppPage
      name={me.full_name ?? ""}
      title="Your account is paused"
      intro="A SkillVerity admin paused it, so it is closed for now and hidden from companies. Nothing was deleted. Contact SkillVerity if you think this is a mistake."
    >
      {null}
    </AppPage>
  );
}
