"use client";

import Link from "next/link";
import { useState } from "react";
import { StatusIcon } from "@/components/icons";
import { Panel, primaryButton, secondaryButton } from "@/components/app/ui";
import type { Trend, Trends } from "@/lib/api";
import { PROVEN_FROM } from "@/lib/scoring";

type Quarter = Trends["quarters"][number];
type Line = Trend & {
  /** Every quarter as a multiple of the first one. */
  times: number[];
  now: number;
  growth: number;
};

const MONTHS = ["January to March", "April to June", "July to September", "October to December"];
const longQuarter = ({ year, quarter }: Quarter) => `${MONTHS[quarter - 1]} ${year}`;
const shortQuarter = ({ year, quarter }: Quarter) => `${["Mar", "Jun", "Sep", "Dec"][quarter - 1]} ${year}`;
const whole = new Intl.NumberFormat("en-GB");
const times = (value: number) => `${value.toFixed(1)}×`;

const HEADING = "text-[clamp(28px,2.7vw,38px)] leading-[1.1] font-semibold tracking-[-0.03em] text-balance";
const PAD = "px-[clamp(20px,2.8vw,40px)] py-7";
/** The least room between two names at the end of the lines, in percent of the chart's height. */
const NAME_ROOM = 8.6;

/**
 * Keeps the names at the end of the lines apart, so that they never cover each other.
 * `ends` holds the height of each line's end, from 0 (bottom) to 100 (top).
 */
function namePlaces(ends: number[]) {
  const places = [...ends];
  // The numbers of the lines, from the lowest end to the highest.
  const fromLowest = ends.map((_, index) => index).sort((a, b) => ends[a]! - ends[b]!);

  // Go up: push a name higher when it is too close to the one below it.
  let lowest = 0;
  for (const index of fromLowest) {
    places[index] = Math.max(places[index]!, lowest);
    lowest = places[index]! + NAME_ROOM;
  }
  // Go down again: push names lower when the top one went above the chart.
  let highest = 100;
  for (const index of [...fromLowest].reverse()) {
    places[index] = Math.min(places[index]!, highest);
    highest = places[index]! - NAME_ROOM;
  }
  return places;
}

/** Turns the number of developers in each quarter into a line that can be compared with others. */
function toLine(trend: Trend): Line {
  const first = trend.developers[0]!;
  const now = trend.developers[trend.developers.length - 1]!;
  return { ...trend, times: trend.developers.map((count) => count / first), now, growth: now / first };
}

export function TrendsBoard({ data, checked }: { data: Trends; checked: string | null }) {
  const { quarters, matched_jobs } = data;
  const lines = data.trends.map(toLine);
  lines.sort((a, b) => b.growth - a.growth); // The fastest one first.
  const [picked, setPicked] = useState(lines[0]!.skill);
  const line = lines.find((item) => item.skill === picked) ?? lines[0]!;
  const first = quarters[0]!;
  const last = quarters[quarters.length - 1]!;

  return (
    <div className="flex flex-col gap-6">
      <div className="grid overflow-hidden rounded-2xl border border-line bg-white min-[1100px]:grid-cols-[minmax(0,9fr)_minmax(0,4fr)]">
        <section className={PAD}>
          <h2 className={HEADING}>How fast each technology is growing</h2>
          <p className="mt-2 text-mute">
            Developers in Pakistan who push code in it, compared with {longQuarter(first)}. Pick one to follow it.
          </p>
          <Chart lines={lines} quarters={quarters} picked={line} onPick={setPicked} />
        </section>
        <Chosen line={line} fastest={line === lines[0]} first={first} last={last} jobs={matched_jobs} />
      </div>

      <Panel className={`grid gap-x-18 gap-y-10 lg:grid-cols-2 ${PAD}`}>
        <MostUsed lines={lines} last={last} onPick={setPicked} />
        <section>
          <h2 className={HEADING}>Where the data comes from</h2>
          <p className="mt-2 text-mute">
            GitHub publishes it every three months.{checked && ` We last looked on ${checked}.`}
          </p>
          <div className="mt-5 border-t border-line pt-4 text-pretty">
            <p>
              <a
                href="https://github.com/github/innovationgraph"
                target="_blank"
                rel="noopener"
                className="font-semibold underline underline-offset-4"
              >
                GitHub Innovation Graph
              </a>
              , free to reuse. It counts the people in Pakistan who pushed code in each language in three months. Docker is counted
              by its Dockerfiles.
            </p>
            <p className="mt-3">
              It shows what developers use, not what employers ask for. The part about jobs comes from your own matches.
            </p>
            <p className="mt-3">More people join GitHub every year, so most lines rise. A line that rises faster than the others is gaining ground.</p>
          </div>
        </section>
      </Panel>
    </div>
  );
}

type ChartProps = { lines: Line[]; quarters: Quarter[]; picked: Line; onPick: (skill: string) => void };

function Chart({ lines, quarters, picked, onPick }: ChartProps) {
  // The highest value of all lines, with a little room above it.
  let highest = 0;
  for (const line of lines) highest = Math.max(highest, ...line.times);
  const top = Math.ceil(highest + 0.2);

  // Where a point is, in percent of the chart: x from the left, y from the bottom.
  const x = (index: number) => 3 + (index / (quarters.length - 1)) * 94;
  const y = (value: number) => (value / top) * 100;
  // An SVG path: M moves to the first point, and L draws a line to the next one.
  const path = (line: Line) =>
    line.times.map((value, index) => `${index === 0 ? "M" : "L"}${x(index)} ${100 - y(value)}`).join("");
  const names = namePlaces(lines.map((line) => y(line.growth)));

  return (
    <div className="mt-9 mb-8 grid grid-cols-[minmax(0,1fr)_138px] gap-3 sm:grid-cols-[minmax(0,1fr)_172px]" role="group" aria-label="Growth of each technology">
      <div className="relative ml-9 h-[380px]">
        {Array.from({ length: top + 1 }, (_, value) => (
          <span key={value} className="absolute inset-x-0 border-t border-line" style={{ bottom: `${y(value)}%` }} aria-hidden="true">
            <span className="absolute -left-9 -translate-y-1/2 text-base text-mute">{value}×</span>
          </span>
        ))}
        <svg className="absolute inset-0 size-full overflow-visible" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {lines.map((line) => (
            <path
              key={line.skill}
              d={path(line)}
              fill="none"
              vectorEffect="non-scaling-stroke"
              strokeWidth={line === picked ? 3.5 : 1.75}
              className={line === picked ? "stroke-orange" : "stroke-[#a9aeac]"}
            />
          ))}
          {/* Again on top, so no other line crosses the chosen one. */}
          <path d={path(picked)} fill="none" vectorEffect="non-scaling-stroke" strokeWidth={3.5} className="stroke-orange" />
        </svg>
        {quarters.map((quarter, index) => (
          <button
            key={index}
            type="button"
            aria-label={`${longQuarter(quarter)}: ${whole.format(picked.developers[index]!)} developers, ${times(picked.times[index]!)}`}
            className="group absolute inset-y-0 -translate-x-1/2 cursor-default outline-none"
            style={{ left: `${x(index)}%`, width: `${94 / (quarters.length - 1)}%` }}
          >
            <span className="absolute inset-y-0 left-1/2 w-px bg-edge opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100" />
            <span
              className="absolute left-1/2 size-2.5 -translate-x-1/2 sm:size-3.5 translate-y-1/2 rounded-full border-2 border-white bg-orange"
              style={{ bottom: `${y(picked.times[index]!)}%` }}
            />
            <span
              className={`pointer-events-none absolute z-10 mb-3.5 rounded-lg bg-ink px-3 py-2 text-left text-base leading-snug whitespace-nowrap text-white opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100 ${index < quarters.length / 2 ? "left-1/2" : "right-1/2"}`}
              style={{ bottom: `${Math.min(y(picked.times[index]!), 78)}%` }}
            >
              <b className="block font-semibold">{`${picked.skill}, ${times(picked.times[index]!)}`}</b>
              {whole.format(picked.developers[index]!)} developers
              <span className="block">{longQuarter(quarter)}</span>
            </span>
            {(index === 0 || index === quarters.length - 1 || index * 2 === quarters.length - 1) && (
              <span className={`absolute -bottom-8 left-1/2 -translate-x-1/2 text-base whitespace-nowrap text-mute ${index && index < quarters.length - 1 ? "max-sm:hidden" : ""}`}>{shortQuarter(quarter)}</span>
            )}
          </button>
        ))}
      </div>
      <div className="relative h-[380px]">
        {lines.map((line, index) => (
          <button
            key={line.skill}
            type="button"
            aria-pressed={line === picked}
            onClick={() => onPick(line.skill)}
            className="absolute left-0 flex h-8 w-full translate-y-1/2 items-center gap-1.5 rounded-lg px-2 text-left sm:gap-2.5 text-base text-mute hover:bg-stone aria-pressed:bg-track aria-pressed:font-semibold aria-pressed:text-ink"
            style={{ bottom: `${names[index]}%` }}
          >
            <b className="w-10 flex-none font-semibold text-ink">{times(line.growth)}</b>
            {line.skill}
          </button>
        ))}
      </div>
    </div>
  );
}

function Chosen({ line, fastest, first, last, jobs }: { line: Line; fastest: boolean; first: Quarter; last: Quarter; jobs: number }) {
  const proven = line.score >= PROVEN_FROM;
  return (
    <section
      aria-live="polite"
      className={`flex flex-col border-line max-[1099px]:border-t min-[1100px]:border-l ${PAD} ${proven ? "bg-stone" : "bg-peach"}`}
    >
      <p className={proven ? "text-mute" : "text-amber"}>{fastest ? "Rising fastest" : "You are following"}</p>
      <h2 className="mt-0.5 text-[40px] leading-[1.1] font-semibold tracking-[-0.04em]">{line.skill}</h2>
      <p className="mt-3.5 text-pretty">
        {`${whole.format(line.now)} developers in Pakistan pushed ${line.skill} code from ${longQuarter(last)}. It was ${whole.format(line.developers[0]!)} from ${longQuarter(first)}.`}
      </p>
      <dl className="mt-5 mb-7 [&>div]:border-t [&>div]:border-ink/15 [&>div]:py-3 [&>div:last-child]:border-b">
        <div>
          <dt className="text-base">Your score</dt>
          <dd className={`flex items-center gap-2 text-2xl font-semibold ${proven ? "text-green" : "text-amber"}`}>
            <StatusIcon proven={proven} size={20} />
            {line.score}
            <span className="text-base">{proven ? "Proven" : "Needs proof"}</span>
          </dd>
        </div>
        <div>
          <dt className="text-base">In your job matches</dt>
          <dd className="flex items-baseline gap-2 text-2xl font-semibold">
            {jobs > 0 && line.jobs}
            <span className="text-base">{jobs ? `of ${jobs} ${jobs === 1 ? "job" : "jobs"}` : "No matches yet"}</span>
          </dd>
        </div>
      </dl>
      <Link
        href={proven ? "/jobs" : `/roadmaps?skill=${encodeURIComponent(line.skill)}`}
        className={`${proven ? secondaryButton : primaryButton} mt-auto`}
      >
        {proven ? "See your jobs" : `Open ${line.skill} roadmap`}
      </Link>
    </section>
  );
}

function MostUsed({ lines, last, onPick }: { lines: Line[]; last: Quarter; onPick: (skill: string) => void }) {
  const sorted = [...lines].sort((a, b) => b.now - a.now);
  return (
    <section>
      <h2 className={HEADING}>Most used</h2>
      <p className="mt-2 text-mute">Developers in Pakistan, {longQuarter(last)}, and your score.</p>
      <ul className="mt-5">
        {sorted.map((line) => {
          const proven = line.score >= PROVEN_FROM;
          return (
            <li key={line.skill} className="border-t border-line">
              <button
                type="button"
                onClick={() => onPick(line.skill)}
                className="grid min-h-13 w-full grid-cols-[104px_minmax(0,1fr)_72px_52px] items-center gap-3 text-left font-semibold hover:bg-[#fafafb]"
              >
                {line.skill}
                <span className="block h-5 rounded-r bg-[#343a38]" style={{ width: `${Math.max((line.now / sorted[0]!.now) * 100, 1)}%` }} aria-hidden="true" />
                <span className="text-right">{whole.format(line.now)}</span>
                <span className={`flex items-center justify-end gap-1.5 ${proven ? "text-green" : "text-amber"}`}>
                  <StatusIcon proven={proven} size={16} />
                  <span className="sr-only">{proven ? "Proven, " : "Needs proof, "}</span>
                  {line.score}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
