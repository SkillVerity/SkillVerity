import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { OpportunityForm } from "@/components/app/admin-forms";
import { AppPage } from "@/components/app/app-page";
import { api, requireMe, type Opportunity } from "@/lib/api";

export const metadata: Metadata = { title: "Edit opportunity" };

export default async function EditOpportunityPage({ params }: PageProps<"/admin/opportunities/[id]">) {
  const me = await requireMe("admin");
  const { id } = await params;
  const item = (await api<Opportunity[]>("/admin/opportunities")).find((one) => one.id === id && one.source === "admin");
  if (!item) notFound();
  return (
    <AppPage
      name={me.full_name}
      title="Edit opportunity"
      intro="Students see your changes at once."
      area="admin"
      back={{ label: "All opportunities", href: "/admin/opportunities" }}
    >
      <OpportunityForm item={item} />
    </AppPage>
  );
}
