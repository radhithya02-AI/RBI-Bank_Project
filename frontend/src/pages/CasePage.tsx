/** One case on the officer's desk: evidence, rules, calculation, draft and the decision. */
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";
import { api, message, useApi } from "../api";
import { Cite, ParagraphList } from "../components/Citation";
import { Evidence } from "../components/Evidence";
import { FinalAnswer } from "../components/FinalAnswer";
import { OfficerDesk } from "../components/OfficerDesk";
import { Timeline } from "../components/Timeline";
import { Button, Card, Loading, Notice, PageTitle } from "../components/ui";
import { day } from "../format";
import type { CaseDetail } from "../types";

export function CasePage() {
  const { number = "" } = useParams();
  const { data: c, error, reload } = useApi<CaseDetail>(`/demo/cases/${number}`);
  const working = c?.status === "working";

  useEffect(() => {
    if (!working) return;
    const timer = setInterval(reload, 1500);
    return () => clearInterval(timer);
  }, [working, reload]);

  if (error) return <Notice tone="bad">{error}</Notice>;
  if (!c) return <Loading />;
  const done = c.status === "closed" || c.status === "manual";
  const left = (
    <>
      <Card title="Complaint" aside="Untrusted text, secrets hidden">
        <p className="whitespace-pre-line">{c.complaint}</p>
      </Card>
      {c.result && <Evidence result={c.result} received={c.received_at} />}
    </>
  );
  const right = (
    <>
      {c.result && (
        <Card title="Rules found for this case" aside="Best match first">
          <ParagraphList ids={c.result.found.map((f) => f.id)} paragraphs={c.paragraphs} />
        </Card>
      )}
      <Card title="Timeline">
        <Timeline events={c.timeline} />
      </Card>
    </>
  );

  return (
    <>
      <Link to="/demo/queue" className="mb-4 inline-flex min-h-6 items-center text-small text-accent underline underline-offset-4">
        Officer queue
      </Link>
      <div className="flex flex-wrap items-start justify-between gap-x-10 gap-y-2">
        <PageTitle sub={`${c.number}, ${c.customer}, ${c.account}`}>{c.title}</PageTitle>
        <p className="mb-6 flex items-baseline gap-3 md:flex-col md:items-end md:gap-1">
          <span className={`font-mono text-title whitespace-nowrap font-medium tabular-nums ${!done && c.days_left <= 14 ? "text-warn" : ""}`}>
            {done ? "Done" : `${c.days_left} days left`}
          </span>
          <span className="text-small text-ink-2">
            {done ? "The limit was" : "Answer by"} {day(c.respond_by)} <Cite id="76Q" />
          </span>
        </p>
      </div>

      {c.status === "new" && <StartAgent number={number} done={reload} />}
      {working && (
        <p role="status" className="mb-6">
          The agent is reading the case
        </p>
      )}
      {c.status === "waiting_customer" && (
        <Notice role="status">
          Waiting for the customer to answer: {c.question}{" "}
          <Link to={`/demo/complaint/${number}`} className="text-accent underline underline-offset-4">
            Answer as the customer
          </Link>
        </Notice>
      )}

      <div className="mt-6 flex flex-col gap-6">
        {c.final && <FinalAnswer c={c} final={c.final} />}
        {c.status === "waiting_officer" && c.result ? (
          <OfficerDesk key={c.timeline.length} c={c} result={c.result} done={reload} left={left} right={right} />
        ) : (
          <div className="grid items-start gap-6 lg:grid-cols-2">
            <div className="flex flex-col gap-6">{left}</div>
            <div className="flex flex-col gap-6">{right}</div>
          </div>
        )}
      </div>
    </>
  );
}

function StartAgent({ number, done }: { number: string; done: () => void }) {
  const [error, setError] = useState<string | null>(null);
  async function run() {
    try {
      await api(`/demo/cases/${number}/run`, {});
      done();
    } catch (problem) {
      setError(message(problem));
    }
  }
  return (
    <div className="mb-6 flex flex-wrap items-center gap-4">
      <Button onClick={run}>Run the agent</Button>
      <span className="text-small text-ink-2">It collects evidence, finds the rules and drafts a letter. It cannot decide</span>
      {error && <Notice tone="bad">{error}</Notice>}
    </div>
  );
}
