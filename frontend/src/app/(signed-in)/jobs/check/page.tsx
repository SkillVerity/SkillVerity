import type { Metadata } from "next";
import { AdCheck } from "@/components/app/ad-check";
import { AppPage } from "@/components/app/ui";
import { requireMe } from "@/lib/api";

export const metadata: Metadata = { title: "Check a job ad" };

export default async function CheckAdPage() {
  const me = await requireMe("student");
  return (
    <AppPage
      name={me.full_name}
      title="Check a job ad"
      intro="Paste an ad from any site to see how you fit. We do not save it."
      current="/jobs"
      back={{ label: "All jobs", href: "/jobs" }}
    >
      <AdCheck />
    </AppPage>
  );
}
