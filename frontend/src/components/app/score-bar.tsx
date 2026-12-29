import { StatusIcon } from "@/components/icons";

type BarProps = { total: number; proven: boolean };

/** A plain bar with the proven line. Companies see dark bars, so colour never looks like praise. */
export function ScoreBar({ total, proven }: BarProps) {
  return (
    <span className="relative block h-3 rounded bg-track" aria-hidden="true">
      <span className={`block h-full rounded ${proven ? "bg-[#343a38]" : "bg-orange"}`} style={{ width: `${total}%` }} />
      <span className="absolute -top-1 left-1/2 -ml-px h-5 w-0.5 bg-ink outline outline-white" />
    </span>
  );
}

export function ScoreNumber({ total, proven }: BarProps) {
  return (
    <span
      className={`inline-flex items-center justify-end gap-[7px] text-2xl leading-none font-semibold tracking-[-0.02em] ${proven ? "text-green" : "text-amber"}`}
    >
      <StatusIcon proven={proven} />
      <span className="sr-only">{proven ? "Proven, " : "Needs proof, "}</span>
      {total}
    </span>
  );
}
