import type { Metadata } from "next";
import { DecisionForm } from "@/components/app/company-forms";
import { AppPage, Panel, PanelTitle } from "@/components/app/ui";
import { api, requireMe, type Company } from "@/lib/api";

export const metadata: Metadata = { title: "Check companies" };

export default async function AdminPage() {
  const me = await requireMe("admin");
  const companies = await api<Company[]>("/admin/companies?status=pending");
  const intro = companies.length
    ? `${companies.length} waiting, oldest first. Every decision is recorded.`
    : "No company is waiting right now.";

  return (
    <AppPage name={me.full_name} title="Check companies" intro={intro}>
      <div className="flex flex-col gap-6">
        {companies.map((company) => {
          const domain = company.work_email.split("@")[1] ?? "";
          const matches = company.website === domain || company.website.endsWith(`.${domain}`);
          return (
            <Panel key={company.id} className="grid gap-6 px-5 py-6 sm:px-8 lg:grid-cols-2">
              <div>
                <PanelTitle>{company.name}</PanelTitle>
                <dl className="mt-3 text-base [overflow-wrap:anywhere]">
                  <Fact name="City" value={company.city} />
                  <Fact name="SECP number" value={company.secp_number} />
                  <Fact name="Website" value={company.website} />
                  <Fact name="Work email" value={company.work_email} />
                </dl>
                {!matches && (
                  <p className="mt-3 rounded-[10px] bg-peach px-4 py-3 text-base">
                    The website and the work email use different addresses. Check that both belong to this company.
                  </p>
                )}
              </div>
              <DecisionForm companyId={company.id} companyName={company.name} />
            </Panel>
          );
        })}
      </div>
    </AppPage>
  );
}

function Fact({ name, value }: { name: string; value: string }) {
  return (
    <div className="flex gap-3 py-1">
      <dt className="w-32 flex-none text-mute">{name}</dt>
      <dd className="min-w-0 font-medium">{value}</dd>
    </div>
  );
}
