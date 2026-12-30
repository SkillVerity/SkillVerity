import type { Metadata } from "next";
import { JobForm, type MatchParts } from "@/components/app/job-form";
import { AppPage } from "@/components/app/app-page";
import { api, requireCompany } from "@/lib/api";

export const metadata: Metadata = { title: "Post a job" };

export default async function PostJobPage() {
  const me = await requireCompany();
  const parts = await api<MatchParts>("/me/company/match-parts");
  return (
    <AppPage
      name={me.full_name}
      title="Post a job"
      intro="Paste your job ad. We find the skills, and you decide which ones count."
      area="employer"
      back={{ label: "All jobs", href: "/company/jobs" }}
    >
      <JobForm city={me.company.city} parts={parts} />
    </AppPage>
  );
}
