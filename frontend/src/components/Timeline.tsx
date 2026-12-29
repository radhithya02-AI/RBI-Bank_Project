/** Who did what, and when. */
import { day, time } from "../format";
import type { TimelineEvent } from "../types";

const ACTOR: Record<string, string> = { customer: "Customer", agent: "Agent", tool: "Tool", officer: "Officer" };

export function Timeline({ events }: { events: TimelineEvent[] }) {
  return (
    <ol className="flex flex-col divide-y divide-line">
      {events.map((e, i) => (
        <li key={i} className="grid grid-cols-[5rem_1fr] gap-x-3 py-2.5 first:pt-0 last:pb-0">
          <span className="text-small text-ink-2">{ACTOR[e.actor] ?? e.actor}</span>
          <span>
            {e.action}
            {e.detail && <span className="block text-small text-ink-2">{e.detail}</span>}
            <span className="block font-mono text-label text-ink-3">
              {day(e.at)}, {time(e.at)}
            </span>
          </span>
        </li>
      ))}
    </ol>
  );
}
