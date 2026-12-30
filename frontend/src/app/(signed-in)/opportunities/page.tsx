import type { Metadata } from "next";
import { OpportunityList } from "@/components/app/opportunity-list";
import { Panel, PanelTitle } from "@/components/app/ui";
import { AppPage } from "@/components/app/app-page";
import { api, requireMe, type Opportunity } from "@/lib/api";

export const metadata: Metadata = { title: "Opportunities" };

const MORE = [
  {
    name: "Devpost",
    about: "Online hackathons, open to everyone",
    href: "https://devpost.com/hackathons?challenge_type[]=online&open_to[]=public&status[]=open",
  },
  { name: "Devfolio", about: "Open hackathons, many in India and online", href: "https://devfolio.co/hackathons/open" },
  { name: "Major League Hacking", about: "Student hackathons this season", href: "https://www.mlh.com/seasons/2027/events" },
  { name: "Kaggle", about: "Data and AI competitions", href: "https://www.kaggle.com/competitions" },
  { name: "Zindi", about: "AI challenges with prizes", href: "https://zindi.world/competitions" },
  { name: "DrivenData", about: "Data competitions for good causes", href: "https://www.drivendata.org/competitions/" },
];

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
      <Panel className="mt-6 px-5 py-6 sm:px-8">
        <PanelTitle>More places to look</PanelTitle>
        <p className="mt-1 text-base text-mute">These sites do not let us copy their lists, so search them yourself. Check that students from Pakistan can join.</p>
        <ul className="mt-4 grid gap-x-8 sm:grid-cols-2 lg:grid-cols-3">
          {MORE.map(({ name, about, href }) => (
            <li key={name} className="border-t border-line">
              <a href={href} target="_blank" rel="noopener" className="block py-3 hover:underline">
                <span className="block font-semibold">{name}</span>
                <span className="block text-base text-mute">{about}</span>
              </a>
            </li>
          ))}
        </ul>
      </Panel>
    </AppPage>
  );
}
