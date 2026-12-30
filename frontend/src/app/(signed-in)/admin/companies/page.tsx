import type { Metadata } from "next";
import Link from "next/link";
import { AppPage } from "@/components/app/app-page";
import { DecisionForm } from "@/components/app/company-forms";
import { choiceLink, Panel, PanelTitle } from "@/components/app/ui";
import { AlertIcon, TickIcon } from "@/components/icons";
import { api, requireMe, type AdminCompany } from "@/lib/api";
import { dayOf } from "@/lib/hiring";

export const metadata: Metadata = { title: "Companies" };

const STATUS: Record<AdminCompany["status"], { name: string; tone: string }> = {
  pending: { name: "Waiting", tone: "text-amber" },
  approved: { name: "Verified", tone: "text-green" },
  needs_correction: { name: "Asked for details", tone: "text-mute" },
  rejected: { name: "Turned down", tone: "text-mute" },
};
const FILTERS = [
  { id: "all", name: "All" },
  { id: "pending", name: "Waiting" },
  { id: "approved", name: "Verified" },
  { id: "needs_correction", name: "Asked for details" },
  { id: "rejected", name: "Turned down" },
];
const PAD = "px-[clamp(20px,2.1vw,30px)]";

export default async function CompaniesPage({ searchParams }: PageProps<"/admin/companies">) {
  const me = await requireMe("admin");
  const all = await api<AdminCompany[]>("/admin/companies");
  const params = await searchParams;
  const show = FILTERS.find((item) => item.id === params.show)?.id ?? "all";
  const companies = all.filter((company) => show === "all" || company.status === show);
  const chosen = companies.find((company) => company.id === params.id) ?? companies[0];

  return (
    <AppPage
      name={me.full_name}
      title="Companies"
      intro="A company can post jobs and see students only after you verify it."
      area="admin"
      aside={
        <nav aria-label="Which companies" className="flex flex-wrap gap-2">
          {FILTERS.map(({ id, name }) => {
            const count = id === "all" ? all.length : all.filter((company) => company.status === id).length;
            return (
              <Link key={id} href={`/admin/companies?show=${id}`} aria-current={id === show ? "page" : undefined} className={choiceLink}>
                {name} {count}
              </Link>
            );
          })}
        </nav>
      }
    >
      {chosen ? (
        <Panel className="grid overflow-hidden lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <ul>
            {companies.map((company) => (
              <li key={company.id} className="border-line not-first:border-t">
                <Link
                  href={`/admin/companies?show=${show}&id=${company.id}`}
                  scroll={false}
                  aria-current={company === chosen ? "true" : undefined}
                  className={`${PAD} flex items-center justify-between gap-4 py-4 -outline-offset-4 hover:bg-[#fafafb] aria-[current=true]:bg-stone`}
                >
                  <span className="min-w-0 [overflow-wrap:anywhere]">
                    <span className="block text-xl leading-snug font-semibold tracking-[-0.01em]">{company.name}</span>
                    <span className="block text-base text-mute">
                      {company.city}, {company.status === "approved" ? jobsLine(company.jobs) : `sent ${dayOf(company.updated_at).toLowerCase()}`}
                    </span>
                  </span>
                  <span className={`inline-flex flex-none items-center gap-2 text-base font-semibold ${STATUS[company.status].tone}`}>
                    {company.status === "pending" && <AlertIcon />}
                    {company.status === "approved" && <TickIcon />}
                    {STATUS[company.status].name}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
          <Details key={chosen.id} company={chosen} />
        </Panel>
      ) : (
        <Panel className={`${PAD} py-7`}>
          <PanelTitle>No company here</PanelTitle>
          <p className="mt-2 text-mute">Companies show up after they send their details.</p>
        </Panel>
      )}
    </AppPage>
  );
}

const jobsLine = (jobs: number) => `${jobs} ${jobs === 1 ? "job" : "jobs"} posted`;

function Details({ company }: { company: AdminCompany }) {
  const domain = company.work_email.split("@")[1] ?? "";
  const matches = company.website === domain || company.website.endsWith(`.${domain}`);
  const facts = [
    ["Registration number", company.secp_number],
    ["Website", company.website],
    ["Contact", company.contact_name],
    ["Email", company.work_email],
  ] as const;
  const sevenDigits = /^\d{7}$/.test(company.secp_number);
  const checks = [
    {
      name: "Registration number",
      detail: sevenDigits ? "Seven digits, the right format" : "It does not have seven digits. Some older numbers look different",
      passed: sevenDigits,
    },
    { name: "Work email", detail: matches ? `Matches ${company.website}` : `${domain} is not the address of the website`, passed: matches },
  ];
  return (
    <section aria-live="polite" className="border-line max-lg:border-t lg:border-l">
      <div className={`${PAD} py-6`}>
        <p className="text-mute">Sent {dayOf(company.updated_at).toLowerCase()}</p>
        <h2 className="text-[38px] leading-tight font-semibold tracking-[-0.035em] [overflow-wrap:anywhere]">{company.name}</h2>
      </div>
      <dl className={`${PAD} grid gap-x-8 gap-y-4 border-y border-line bg-stone py-5 sm:grid-cols-2`}>
        {facts.map(([name, value]) => (
          <div key={name} className="min-w-0">
            <dt className="text-base text-mute">{name}</dt>
            <dd className="font-semibold [overflow-wrap:anywhere]">{value}</dd>
          </div>
        ))}
      </dl>
      <h3 className={`${PAD} py-4 text-xl font-semibold tracking-[-0.01em]`}>Checks</h3>
      <ul>
        {checks.map(({ name, detail, passed }) => (
          <li key={name} className={`${PAD} flex items-center justify-between gap-4 border-t border-line py-3`}>
            <span>
              <span className="block font-medium">{name}</span>
              <span className="block text-base text-mute">{detail}</span>
            </span>
            <span className={`inline-flex items-center gap-2 text-base font-semibold ${passed ? "text-green" : "text-amber"}`}>
              {passed ? <TickIcon /> : <AlertIcon />}
              {passed ? "Passed" : "Look closer"}
            </span>
          </li>
        ))}
        <OwnCheck name="Website" detail="Open it, and see that it is a real company" link={`https://${company.website}`} label="Open website" />
        <OwnCheck name="SECP register" detail={`Look up ${company.secp_number} and compare the name`} link="https://eservices.secp.gov.pk/eServices/NameSearch.jsp" label="Open SECP" />
      </ul>
      <div className={`${PAD} border-t border-line py-6`}>
        {company.status === "pending" ? (
          <DecisionForm companyId={company.id} companyName={company.name} />
        ) : (
          <p>
            <b className="font-semibold">{STATUS[company.status].name}.</b> {company.review_note}
          </p>
        )}
      </div>
    </section>
  );
}

/** A check that only a person can do. */
function OwnCheck({ name, detail, link, label }: { name: string; detail: string; link: string; label: string }) {
  return (
    <li className={`${PAD} flex items-center justify-between gap-4 border-t border-line py-3`}>
      <span className="min-w-0 [overflow-wrap:anywhere]">
        <span className="block font-medium">{name}</span>
        <span className="block text-base text-mute">{detail}</span>
      </span>
      <a href={link} target="_blank" rel="noopener noreferrer" className="flex-none text-base font-semibold underline underline-offset-4">
        {label}
      </a>
    </li>
  );
}
