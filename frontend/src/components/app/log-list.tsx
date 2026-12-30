import type { LogRow } from "@/lib/api";
import { describeAction } from "@/lib/admin";
import { timeOf } from "@/lib/hiring";

/** Entries of the record: when, what and who. */
export function LogList({ rows }: { rows: LogRow[] }) {
  return (
    <ul>
      {rows.map((row) => {
        const { title, why, who } = describeAction(row);
        return (
          <li
            key={row.id}
            className="grid gap-x-6 gap-y-1 border-t border-line px-[clamp(20px,2.1vw,30px)] py-3 sm:grid-cols-[64px_minmax(0,1fr)_auto] sm:items-center"
          >
            <span className="text-base text-mute">{timeOf(row.at)}</span>
            <span className="min-w-0 [overflow-wrap:anywhere]">
              <span className="block font-semibold">{title}</span>
              {why && <span className="block text-base text-mute">{why}</span>}
            </span>
            <span className="text-base">{who}</span>
          </li>
        );
      })}
    </ul>
  );
}
