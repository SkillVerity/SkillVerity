"use client";

import { useActionState, useId, useState } from "react";
import { choiceClass, smallChoice, ErrorText, inputClass, PanelTitle, primaryButton } from "@/components/app/ui";
import { inviteToInterview } from "@/lib/hiring-actions";

type Props = {
  people: { id: string; name: string; hint: string }[];
  startPerson: string | null;
  days: { iso: string; label: string }[];
  hours: string[];
  /** Times that cannot be chosen, as "2026-12-30T11". */
  taken: string[];
};

export function InterviewForm({ people, startPerson, days, hours, taken }: Props) {
  const id = useId();
  const [state, action, pending] = useActionState(inviteToInterview, {});
  const [person, setPerson] = useState(startPerson ?? people[0]?.id ?? "");
  const [day, setDay] = useState(days[0]?.iso ?? "");
  const [place, setPlace] = useState<"online" | "office">("online");
  // After an invitation is sent, that person is no longer in the list.
  const chosen = people.some((item) => item.id === person) ? person : (people[0]?.id ?? "");
  const free = hours.filter((hour) => !taken.includes(`${day}T${hour}`));
  const label = "text-base font-semibold";

  return (
    <form action={action} className="flex flex-col gap-5">
      <PanelTitle>Invite to an interview</PanelTitle>
      <input type="hidden" name="application_id" value={chosen} />
      <input type="hidden" name="day" value={day} />
      <input type="hidden" name="place" value={place} />
      <div>
        <p className={`${label} mb-2`}>Person on your shortlist</p>
        {!people.length && <p className="text-mute">Shortlist someone first. Then you can invite them here.</p>}
        <div role="group" aria-label="Person on your shortlist" className="flex flex-col gap-2">
          {people.map((item) => (
            <button key={item.id} type="button" aria-pressed={item.id === chosen} onClick={() => setPerson(item.id)} className={`${choiceClass} px-4 py-2 text-left`}>
              <span className="block [overflow-wrap:anywhere]">{item.name}</span>
              <span className="block font-normal text-mute">{item.hint}</span>
            </button>
          ))}
        </div>
      </div>
      <div>
        <p className={`${label} mb-2`}>Day and time</p>
        <div role="group" aria-label="Day" className="grid grid-cols-2 gap-2">
          {days.map((item) => (
            <button key={item.iso} type="button" aria-pressed={item.iso === day} onClick={() => setDay(item.iso)} className={`${smallChoice}`}>
              {item.label}
            </button>
          ))}
        </div>
        {!days.length && <p className="text-mute">This week has no days left. Choose the next week.</p>}
        <select name="hour" aria-label="Time" className={`${inputClass} mt-2`}>
          {free.map((hour) => (
            <option key={hour} value={hour}>
              {hour}:00 to {String(Number(hour) + 1).padStart(2, "0")}:00
            </option>
          ))}
        </select>
      </div>
      <div>
        <p className={`${label} mb-2`}>Place</p>
        <div role="group" aria-label="Place" className="flex gap-2">
          {(["online", "office"] as const).map((option) => (
            <button key={option} type="button" aria-pressed={place === option} onClick={() => setPlace(option)} className={`${smallChoice} px-4`}>
              {option === "online" ? "Online" : "Our office"}
            </button>
          ))}
        </div>
        <label htmlFor={`${id}-details`} className={`${label} mt-4 mb-2 block`}>
          {place === "online" ? "Link to the call" : "Address"}
        </label>
        <input id={`${id}-details`} name="details" maxLength={300} className={inputClass} />
      </div>
      <p className="text-base text-mute">They see the invitation on SkillVerity, and can ask for another time.</p>
      <ErrorText>{state.error}</ErrorText>
      {state.done && (
        <p role="status" className="font-semibold">
          {state.done}
        </p>
      )}
      <button disabled={pending || !people.length || !free.length} className={primaryButton}>
        {pending ? "Sending" : "Send invitation"}
      </button>
    </form>
  );
}
