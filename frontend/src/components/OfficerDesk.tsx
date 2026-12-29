/** The decision. The officer confirms facts and a route, the rules engine shows the result, and only then can it be approved. */
import { useEffect, useState } from "react";
import { api, message } from "../api";
import { CATEGORY, CHOICE, isZero } from "../format";
import type { AgentResult, CaseDetail, Category, Choice, Decision, OfficerInput, Preview } from "../types";
import { Conditions } from "./Conditions";
import { Passbook } from "./Passbook";
import { Button, Card, Field, inputStyle, Notice, Option } from "./ui";

function sameResult(a: Decision, b: Decision): boolean {
  return a.outcome === b.outcome && a.reason === b.reason && a.compensation === b.compensation && a.reversal === b.reversal;
}

export function OfficerDesk({ c, result, done }: { c: CaseDetail; result: AgentResult; done: () => void }) {
  const [category, setCategory] = useState<Category | "">("");
  const [choice, setChoice] = useState<Choice>("rules");
  const [genuine, setGenuine] = useState(false);
  const [ncrp, setNcrp] = useState<"" | "yes" | "no">("");
  const [ncrpOn, setNcrpOn] = useState("");
  const [paidBefore, setPaidBefore] = useState<"" | "yes" | "no">("");
  const [note, setNote] = useState("");
  const [edited, setEdited] = useState<string | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const facts = JSON.stringify({
    category: category || result.suggestion.category,
    choice,
    // Before the officer confirms, the calculation is provisional, like the agent's own.
    bona_fide: true,
    ncrp_answer: ncrp && (ncrp === "no" || ncrpOn) ? ncrp : null,
    ncrp_on: ncrp === "yes" && ncrpOn ? ncrpOn : null,
    prior_compensation: paidBefore ? paidBefore === "yes" : null,
  });

  useEffect(() => {
    let current = true;
    api<Preview>(`/demo/cases/${c.number}/preview`, { action: "approve", ...(JSON.parse(facts) as object) }).then(
      (p) => {
        if (!current) return;
        setPreview(p);
        setPreviewError(null);
        setEdited(null); // a letter written for another result must not be kept
      },
      (problem: unknown) => {
        if (current) setPreviewError(message(problem));
      },
    );
    return () => {
      current = false;
    };
  }, [c.number, facts]);

  const decision = preview?.decision ?? result.decision;
  const agentLetter = sameResult(decision, result.decision);
  const letter = edited ?? (agentLetter ? result.draft.letter : (preview?.letter ?? ""));
  const undecided = decision.outcome === "OFFICER_REVIEW";
  const records = result.evidence;

  async function send(action: OfficerInput["action"]) {
    setBusy(true);
    setError(null);
    const body: OfficerInput = {
      ...(JSON.parse(facts) as Pick<OfficerInput, "choice" | "ncrp_answer" | "ncrp_on" | "prior_compensation">),
      action,
      category: category || null,
      bona_fide: genuine || null,
      letter: action === "approve" ? letter : null,
      note,
    };
    try {
      await api(`/demo/cases/${c.number}/act`, body);
      done();
    } catch (problem) {
      setError(message(problem));
      setBusy(false);
    }
  }

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div className="flex flex-col gap-6">
        {result.warnings.length > 0 && (
          <Notice tone="warn">
            <ul className="flex flex-col gap-1">
              {result.warnings.map((w) => (
                <li key={w}>{w}</li>
              ))}
            </ul>
          </Notice>
        )}
        <Passbook decision={decision} heading={c.words.outcomes[decision.outcome]} reason={c.words.reasons[decision.reason] ?? ""} />
        {decision.conditions.length > 0 && (
          <Card title="Conditions for compensation" aside="All eight must be met">
            <Conditions items={decision.conditions} />
            {decision.assumptions.map((a) => (
              <p key={a} className="mt-3 text-small text-ink-3">
                {a}
              </p>
            ))}
          </Card>
        )}
      </div>

      <Card title="Your decision" aside="Nothing is final until you approve">
        <div className="flex flex-col gap-5">
          <Field label="Who was at fault?" hint={`The agent suggests: ${CATEGORY[result.suggestion.category]}. The bank must be able to prove it [76K]`}>
            <select className={inputStyle} value={category} onChange={(e) => setCategory(e.target.value as Category | "")}>
              <option value="">Choose to confirm</option>
              {Object.entries(CATEGORY).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </Field>

          {!records.ncrp_known && (
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Reported to 1930 or the portal?">
                <select className={inputStyle} value={ncrp} onChange={(e) => setNcrp(e.target.value as "" | "yes" | "no")}>
                  <option value="">Not known</option>
                  <option value="yes">Yes, checked</option>
                  <option value="no">No</option>
                </select>
              </Field>
              {ncrp === "yes" && (
                <Field label="Date of that report">
                  <input className={inputStyle} type="date" value={ncrpOn} onChange={(e) => setNcrpOn(e.target.value)} />
                </Field>
              )}
            </div>
          )}
          {records.prior_compensation === null && (
            <Field label="Compensated before?">
              <select className={inputStyle} value={paidBefore} onChange={(e) => setPaidBefore(e.target.value as "" | "yes" | "no")}>
                <option value="">Not known</option>
                <option value="yes">Yes</option>
                <option value="no">No, checked</option>
              </select>
            </Field>
          )}

          <Field label="Route" hint={undecided ? "The rules do not settle this case, so you choose" : undefined}>
            <select className={inputStyle} value={choice} onChange={(e) => setChoice(e.target.value as Choice)}>
              {(Object.keys(CHOICE) as Choice[])
                .filter((x) => x !== "split_after_report" || !isZero(records.loss_after_report))
                .map((x) => (
                  <option key={x} value={x}>
                    {CHOICE[x]}
                  </option>
                ))}
            </select>
          </Field>
          {previewError && <Notice tone="warn">{previewError}</Notice>}

          {!isZero(decision.compensation) && (
            <Option
              type="checkbox"
              checked={genuine}
              onChange={(e) => setGenuine(e.target.checked)}
              label="I have established that this loss is genuine"
              detail="Needed before any compensation is paid [76T]"
            />
          )}

          <Field
            label="Letter to the customer"
            hint={
              edited !== null
                ? "Edited by you. Amounts, dates and paragraphs are checked when you approve"
                : agentLetter && result.draft.written_by === "model"
                  ? "Drafted by the AI model and checked against the rules"
                  : "Standard letter, filled in from the calculation"
            }
          >
            <textarea
              className={`${inputStyle} min-h-72 py-2 text-small`}
              maxLength={4000}
              value={letter}
              onChange={(e) => setEdited(e.target.value)}
            />
          </Field>

          <Field label="Note" hint="Needed to ask the customer, to reject the draft, or to use another route">
            <textarea className={`${inputStyle} min-h-20 py-2`} maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} />
          </Field>

          {error && (
            <Notice tone="bad" role="alert">
              {error}
            </Notice>
          )}
          <div className="flex flex-wrap gap-3">
            <Button disabled={busy} onClick={() => send("approve")}>
              Approve
            </Button>
            <Button kind="secondary" disabled={busy} onClick={() => send("ask")}>
              Ask the customer
            </Button>
            <Button kind="secondary" disabled={busy} onClick={() => send("reject")}>
              Reject the draft
            </Button>
          </div>
          <p className="text-small text-ink-3">Rejecting the draft takes the case out of the agent, to be handled by hand</p>
        </div>
      </Card>
    </div>
  );
}
