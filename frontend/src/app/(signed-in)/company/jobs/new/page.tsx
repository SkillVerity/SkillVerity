import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { JobForm } from "@/components/app/job-form";
import { AppPage } from "@/components/app/ui";
import { requireMe } from "@/lib/api";

export const metadata: Metadata = { title: "Post a job" };

export default async function PostJobPage() {
  const me = await requireMe("employer");
  if (me.company?.status !== "approved") redirect("/company");
  return (
    <AppPage
      name={me.full_name}
      title="Post a job"
      intro="Paste your job ad. We find the skills, and you decide which ones count."
      current="/company/jobs"
      back={{ label: "All jobs", href: "/company/jobs" }}
    >
      <JobForm city={me.company.city} />
    </AppPage>
  );
}
