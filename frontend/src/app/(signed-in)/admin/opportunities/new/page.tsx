import type { Metadata } from "next";
import { OpportunityForm } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { requireMe } from "@/lib/api";

export const metadata: Metadata = { title: "Add opportunity" };

export default async function NewOpportunityPage() {
  const me = await requireMe("admin");
  return (
    <AppPage
      name={me.full_name}
      title="Add opportunity"
      intro="For hackathons and scholarships from sites that have no feed we may use. Read the organiser’s own page first."
      area="admin"
      back={{ label: "All opportunities", href: "/admin/opportunities" }}
    >
      <OpportunityForm />
    </AppPage>
  );
}
