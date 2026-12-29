import type { Metadata } from "next";
import { TrendsBoard } from "@/components/app/trends-board";
import { AppPage } from "@/components/app/app-page";
import { Panel, PanelTitle } from "@/components/app/ui";
import { api, requireMe, type Trends } from "@/lib/api";
import { longDate } from "@/lib/sources";

export const metadata: Metadata = { title: "Trends" };

export default async function TrendsPage() {
  const me = await requireMe("student");
  const data = await api<Trends>("/me/trends");
  return (
    <AppPage
      name={me.full_name}
      title="Trends"
      intro="Which technologies developers in Pakistan build with, and which are growing."
      area="student"
    >
      {data.trends.length && data.quarters.length > 1 ? (
        <TrendsBoard data={data} checked={data.checked_at && longDate.format(new Date(data.checked_at))} />
      ) : (
        <Panel className="px-[clamp(20px,2.8vw,40px)] py-7">
          <PanelTitle>No figures yet</PanelTitle>
          <p className="mt-2 text-mute">They come from GitHub’s open data, and we could not read it yet. Look again tomorrow.</p>
        </Panel>
      )}
    </AppPage>
  );
}
