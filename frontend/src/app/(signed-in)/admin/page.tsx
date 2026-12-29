import type { Metadata } from "next";
import { OpportunityForm } from "@/components/app/admin-forms";
import { DecisionForm } from "@/components/app/company-forms";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle, smallButton } from "@/components/app/ui";
import { api, requireMe, type Company, type JobSource, type Opportunity } from "@/lib/api";
import { removeOpportunity } from "@/lib/profile-actions";
import { longDate, sourceName } from "@/lib/sources";

export const metadata: Metadata = { title: "Admin" };

export default async function AdminPage() {
  const me = await requireMe("admin");
  const [companies, sources, added] = await Promise.all([
    api<Company[]>("/admin/companies?status=pending"),
    api<JobSource[]>("/admin/sources"),
    api<Opportunity[]>("/admin/opportunities"),
  ]);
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
        <div className="grid items-start gap-6 lg:grid-cols-2">
          <Panel className="px-5 py-6 sm:px-8">
            <PanelTitle>Add an opportunity</PanelTitle>
            <p className="mt-1 mb-5 text-base text-mute">For hackathons and scholarships from sites that have no feed we may use.</p>
            <OpportunityForm />
            {added.length > 0 && (
              <ul className="mt-6 border-b border-line">
                {added.map((item) => (
                  <li key={item.id} className="flex items-center justify-between gap-4 border-t border-line py-3">
                    <span className="min-w-0 [overflow-wrap:anywhere]">
                      <span className="block font-semibold">{item.title}</span>
                      {item.closes_at && (
                        <span className="text-base text-mute">Closes {longDate.format(new Date(item.closes_at))}</span>
                      )}
                    </span>
                    <form action={removeOpportunity}>
                      <input type="hidden" name="opportunity_id" value={item.id} />
                      <button className={smallButton} aria-label={`Remove ${item.title}`}>
                        Remove
                      </button>
                    </form>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
          <Panel className="px-5 py-6 sm:px-8">
            <PanelTitle>Where jobs come from</PanelTitle>
            <ul className="mt-4 border-b border-line">
              {sources.map((site) => (
                <li key={site.source} className="border-t border-line py-3">
                  <span className="font-semibold">{sourceName(site.source)}</span>
                  <span className={`block text-base ${site.problem ? "text-red" : "text-mute"}`}>{sourceStatus(site)}</span>
                </li>
              ))}
            </ul>
          </Panel>
        </div>
      </div>
    </AppPage>
  );
}

function sourceStatus({ ready, finished_at, found, problem }: JobSource) {
  if (!ready) return "Waiting for its key in the .env file";
  if (!finished_at) return "Not checked yet";
  return `${problem ?? `${found} found.`} Last checked ${longDate.format(new Date(finished_at))}`;
}

function Fact({ name, value }: { name: string; value: string }) {
  return (
    <div className="flex gap-3 py-1">
      <dt className="w-32 flex-none text-mute">{name}</dt>
      <dd className="min-w-0 font-medium">{value}</dd>
    </div>
  );
}
