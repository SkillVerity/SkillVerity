import type { Metadata } from "next";
import { OpportunityList } from "@/components/app/opportunity-list";
import { AppPage } from "@/components/app/app-page";
import { api, requireMe, type Opportunity } from "@/lib/api";

export const metadata: Metadata = { title: "Opportunities" };

export default async function OpportunitiesPage() {
  const me = await requireMe("student");
  const items = await api<Opportunity[]>("/me/opportunities");
  return (
    <AppPage
      name={me.full_name}
      title="Opportunities"
      intro={
        items.length
          ? "Hackathons, contests, internships and scholarships for students, closing soonest first."
          : "Nothing is open right now. New ones will show here."
      }
      area="student"
    >
      {items.length > 0 && <OpportunityList items={items} now={new Date().toISOString()} />}
    </AppPage>
  );
}
