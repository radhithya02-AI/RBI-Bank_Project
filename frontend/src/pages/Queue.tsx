/** The officer's list of cases, nearest deadline first. */
import { useEffect, useState } from "react";
import { Link } from "react-router";
import { api, message, useApi } from "../api";
import type { Meta } from "../components/Layout";
import { Button, Loading, Notice, PageTitle } from "../components/ui";
import { day, OUTCOME, rupees, STATUS } from "../format";
import type { CaseSummary } from "../types";

const COLUMNS = "md:grid-cols-[7rem_minmax(0,1fr)_7rem_9rem_10rem]";
const SOON_DAYS = 14;

export function Queue() {
  const { data: cases, error, reload } = useApi<CaseSummary[]>("/demo/cases");
  const { data: meta } = useApi<Meta>("/meta");
  const [problem, setProblem] = useState<string | null>(null);
  const working = cases?.some((c) => c.status === "working");
  const fresh = cases?.filter((c) => c.status === "new") ?? [];

  useEffect(() => {
    if (!working) return;
    const timer = setInterval(reload, 1500);
    return () => clearInterval(timer);
  }, [working, reload]);

  async function runAll() {
    setProblem(null);
    try {
      for (const c of fresh) await api(`/demo/cases/${c.number}/run`, {});
    } catch (e) {
      setProblem(message(e));
    }
    reload();
  }

  const open = cases?.filter((c) => c.status !== "closed" && c.status !== "manual") ?? [];
  const soon = open.filter((c) => c.days_left <= SOON_DAYS).length;

  return (
    <>
      <PageTitle sub={cases ? `${open.length} open cases, ${soon} due within ${SOON_DAYS} days. Nearest deadline first` : undefined}>
        Officer queue
      </PageTitle>
      {(error ?? problem) && <Notice tone="bad">{error ?? problem}</Notice>}
      {!cases && !error && <Loading />}
      {fresh.length > 0 && !meta?.live && (
        <div className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-3">
          <Button onClick={runAll}>
            Run the agent on {fresh.length} new {fresh.length === 1 ? "case" : "cases"}
          </Button>
          <span className="text-small text-ink-2">It prepares each case and stops for you to decide</span>
        </div>
      )}
      {cases && (
        <div className="overflow-hidden rounded-card border border-line bg-surface">
          <div aria-hidden className={`hidden gap-4 border-b border-line bg-raised px-4 py-2 text-small text-ink-2 md:grid ${COLUMNS}`}>
            <span>Answer due</span>
            <span>Case</span>
            <span className="text-right">Loss</span>
            <span>Rules say</span>
            <span>Status</span>
          </div>
          <ul className="divide-y divide-line">
            {cases.map((c) => (
              <Row key={c.number} c={c} />
            ))}
          </ul>
        </div>
      )}
    </>
  );
}

function Row({ c }: { c: CaseSummary }) {
  const done = c.status === "closed" || c.status === "manual";
  const urgent = !done && c.days_left <= SOON_DAYS;
  return (
    <li>
      <Link
        to={`/demo/cases/${c.number}`}
        className={`grid grid-cols-[5rem_1fr] items-center gap-x-4 gap-y-1 px-4 py-3 transition-colors hover:bg-raised ${COLUMNS}`}
      >
        <span className="row-span-2 flex flex-col self-start md:row-span-1 md:self-center">
          <span className={`font-mono font-medium tabular-nums ${urgent ? "text-warn" : done ? "text-ink-3" : ""}`}>
            {done ? "Done" : `${c.days_left} days`}
          </span>
          <span className="text-label text-ink-3">{day(c.respond_by)}</span>
        </span>
        <span className="min-w-0">
          <span className="block font-medium">{c.title}</span>
          <span className="block text-small text-ink-2">
            <span className="font-mono">{c.number}</span>, {c.customer}
          </span>
        </span>
        <span className="col-start-2 font-mono text-small tabular-nums md:col-start-auto md:text-right">{c.gross ? rupees(c.gross) : <span className="hidden text-ink-3 md:inline">Not run</span>}</span>
        <span className={`col-start-2 text-small md:col-start-auto ${c.outcome === "OFFICER_REVIEW" ? "text-warn" : ""}`}>
          {c.outcome ? OUTCOME[c.outcome] : <span className="hidden text-ink-3 md:inline">Not run</span>}
        </span>
        <span className="col-start-2 text-small text-ink-2 md:col-start-auto">{STATUS[c.status]}</span>
      </Link>
    </li>
  );
}
