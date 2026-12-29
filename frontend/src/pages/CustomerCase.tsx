/** What the customer sees after filing: the acknowledgement, any question, and the final letter. */
import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";
import { api, message, useApi } from "../api";
import { Cite, Linked } from "../components/Citation";
import { Button, Card, Field, inputStyle, Loading, Notice, PageTitle } from "../components/ui";
import { day, time } from "../format";
import type { CaseDetail } from "../types";

export function CustomerCase() {
  const { number = "" } = useParams();
  const { data: c, error, reload } = useApi<CaseDetail>(`/demo/cases/${number}`);
  const busy = c?.status === "working";

  useEffect(() => {
    if (!busy) return;
    const timer = setInterval(reload, 1500);
    return () => clearInterval(timer);
  }, [busy, reload]);

  return (
    <div className="flex max-w-2xl flex-col gap-6">
      <PageTitle sub="This is what the customer sees">{`Complaint ${number}`}</PageTitle>
      {error && <Notice tone="bad">{error}</Notice>}
      {!c && !error && <Loading />}
      {c && (
        <>
          <Card title="Your complaint is registered" aside={<Cite id="76I" />}>
            <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
              <dt className="text-ink-2">Number</dt>
              <dd className="font-mono">{c.number}</dd>
              <dt className="text-ink-2">Received</dt>
              <dd className="font-mono">
                {day(c.received_at)}, {time(c.received_at)}
              </dd>
              <dt className="text-ink-2">Answer due by</dt>
              <dd className="font-mono">
                {day(c.respond_by)} <Cite id="76Q" />
              </dd>
            </dl>
            <p className="mt-4 text-ink-2">
              Please also report the fraud on 1930 or at cybercrime.gov.in within 5 calendar days <Cite id="76J" />
            </p>
          </Card>

          {c.status === "waiting_customer" && <AnswerForm number={number} question={c.question ?? ""} done={reload} />}

          {c.final?.letter ? (
            <Card title="The bank's answer">
              <p className="whitespace-pre-line">
                <Linked>{c.final.letter}</Linked>
              </p>
            </Card>
          ) : (
            c.status !== "waiting_customer" && (
              <p role="status">
                {c.status === "manual" ? "An officer is handling this case by hand" : "An officer will check your case. No decision has been made yet"}
              </p>
            )
          )}
          <Link to={`/demo/cases/${number}`} className="self-start text-accent underline underline-offset-4">
            See this case as the officer
          </Link>
        </>
      )}
    </div>
  );
}

function AnswerForm({ number, question, done }: { number: string; question: string; done: () => void }) {
  const [text, setText] = useState("");
  const [ncrp, setNcrp] = useState("unknown");
  const [ncrpOn, setNcrpOn] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    try {
      await api(`/demo/cases/${number}/answer`, {
        text,
        ncrp_answer: ncrp,
        ncrp_on: ncrp === "yes" && ncrpOn ? ncrpOn : null,
      });
      done();
    } catch (problem) {
      setError(message(problem));
    }
  }

  return (
    <Card title="The bank has a question">
      <form onSubmit={submit} className="flex flex-col gap-4">
        <p>{question}</p>
        <Field label="Your answer">
          <textarea className={`${inputStyle} min-h-24 py-2`} required minLength={2} maxLength={1500} value={text} onChange={(e) => setText(e.target.value)} />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Reported to 1930 or cybercrime.gov.in?">
            <select className={inputStyle} value={ncrp} onChange={(e) => setNcrp(e.target.value)}>
              <option value="unknown">No change</option>
              <option value="yes">Yes</option>
              <option value="no">No</option>
            </select>
          </Field>
          {ncrp === "yes" && (
            <Field label="Date of that report">
              <input className={inputStyle} type="date" required value={ncrpOn} onChange={(e) => setNcrpOn(e.target.value)} />
            </Field>
          )}
        </div>
        {error && (
          <Notice tone="bad" role="alert">
            {error}
          </Notice>
        )}
        <Button type="submit" className="self-start">
          Send answer
        </Button>
      </form>
    </Card>
  );
}
