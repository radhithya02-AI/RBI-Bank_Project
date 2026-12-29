/** Every action on every case of this visitor, newest first. */
import { Link } from "react-router";
import { useApi } from "../api";
import { Loading, Notice, PageTitle } from "../components/ui";
import { day, time } from "../format";
import type { TimelineEvent } from "../types";

export function Audit() {
  const { data, error } = useApi<(TimelineEvent & { number: string })[]>("/demo/audit");
  return (
    <>
      <PageTitle sub="Who did what on each case, newest first. Entries are only ever added">Audit log</PageTitle>
      {error && <Notice tone="bad">{error}</Notice>}
      {!data && !error && <Loading />}
      {data && (
        <ul className="divide-y divide-line overflow-hidden rounded-card border border-line bg-surface">
          {data.map((e, i) => (
            <li key={i} className="grid gap-x-4 gap-y-0.5 px-4 py-3 md:grid-cols-[10rem_5rem_6rem_1fr]">
              <span className="font-mono text-small text-ink-2 tabular-nums">
                {day(e.at)}, {time(e.at)}
              </span>
              <Link to={`/demo/cases/${e.number}`} className="font-mono text-small text-accent underline underline-offset-4">
                {e.number}
              </Link>
              <span className="text-small text-ink-2 capitalize">{e.actor}</span>
              <span>
                {e.action}
                {e.detail && <span className="block text-small text-ink-2">{e.detail}</span>}
              </span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
