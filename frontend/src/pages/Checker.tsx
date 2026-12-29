/** The public checker. A short form, answered by the rules engine alone. Nothing is saved. */
import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, message } from "../api";
import { Linked, ParagraphList } from "../components/Citation";
import { Conditions } from "../components/Conditions";
import { DayRuler } from "../components/DayRuler";
import { Passbook } from "../components/Passbook";
import { Button, Field, inputStyle, Notice, Option } from "../components/ui";
import { day } from "../format";
import type { Category, CheckResult } from "../types";

interface Form {
  what_happened: Category | "";
  amount_lost: string;
  amount_recovered: string;
  fraud_date: string;
  bank_report_date: string;
  portal_report_date: string;
  person: string;
  abroad: string;
  compensated_before: string;
  bank_type: string;
}

const EMPTY: Form = {
  what_happened: "",
  amount_lost: "",
  amount_recovered: "",
  fraud_date: "",
  bank_report_date: "",
  portal_report_date: "",
  person: "individual",
  abroad: "no",
  compensated_before: "no",
  bank_type: "commercial",
};

const EXAMPLE: Form = {
  ...EMPTY,
  what_happened: "customer_negligence",
  amount_lost: "40000",
  fraud_date: "2027-02-01",
  bank_report_date: "2027-02-03",
  portal_report_date: "2027-02-03",
};

const HAPPENED: { value: Category; label: string; detail: string }[] = [
  { value: "customer_negligence", label: "I was tricked", detail: "I shared an OTP, PIN or card details, or installed an app" },
  { value: "bank_negligence", label: "The bank was at fault", detail: "No SMS alert, a system failure, or it did not act on my report" },
  { value: "third_party_breach", label: "Another company was at fault", detail: "A SIM swap, or a problem at a payment app or shop" },
  { value: "coercion", label: "I was threatened", detail: "For example a fake police call or digital arrest" },
  { value: "unclear", label: "I do not know", detail: "Money left my account and I cannot tell how" },
];

interface Answer {
  form: Form;
  result: CheckResult;
}

async function check(form: Form): Promise<Answer> {
  const result = await api<CheckResult>("/check", {
    ...form,
    amount_recovered: form.amount_recovered || "0",
    bank_report_date: form.bank_report_date || null,
    portal_report_date: form.portal_report_date || null,
    abroad: form.abroad === "yes",
  });
  return { form, result };
}

export function Checker() {
  const [form, setForm] = useState(EMPTY);
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [example, setExample] = useState<Answer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const resultHeading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    document.title = "Lost money to online fraud? | Fraud Claims Agent";
    // The example on the right is a real answer from the rules engine, not a picture.
    check(EXAMPLE).then(setExample, () => undefined);
  }, []);

  useEffect(() => {
    if (answer) {
      resultHeading.current?.focus({ preventScroll: true });
      resultHeading.current?.scrollIntoView({ block: "nearest" });
    }
  }, [answer]);

  const set = (key: keyof Form) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      setAnswer(await check(form));
    } catch (problem) {
      setError(message(problem));
    }
    setBusy(false);
  }

  const shown = answer ?? example;

  return (
    <div className="grid items-start gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,7fr)_minmax(0,6fr)]">
      <div className="flex flex-col gap-8">
        <header className="flex flex-col gap-4">
          <h1 className="text-title tracking-[-0.02em] md:text-hero">Lost money to online fraud? Check what you may be owed</h1>
          <p className="max-w-xl text-lead text-ink-2">
            From 1 January 2027, RBI has new rules for banks. Answer a few questions to see what they say about your case.
            Nothing you type is saved.
          </p>
        </header>

        <form onSubmit={submit} className="flex flex-col gap-6">
          <fieldset className="flex flex-col gap-2">
            <legend className="mb-2 text-small font-medium">What happened?</legend>
            {HAPPENED.map((h) => (
              <Option
                key={h.value}
                type="radio"
                name="what_happened"
                required
                value={h.value}
                checked={form.what_happened === h.value}
                onChange={set("what_happened")}
                label={h.label}
                detail={h.detail}
              />
            ))}
          </fieldset>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Amount lost, in rupees">
              <input
                className={inputStyle}
                inputMode="decimal"
                pattern="[0-9]+(\.[0-9]{1,2})?"
                title="Digits only, such as 40000"
                required
                value={form.amount_lost}
                onChange={set("amount_lost")}
              />
            </Field>
            <Field label="Amount already returned to you">
              <input
                className={inputStyle}
                inputMode="decimal"
                pattern="[0-9]+(\.[0-9]{1,2})?"
                title="Digits only, such as 5000"
                placeholder="0"
                value={form.amount_recovered}
                onChange={set("amount_recovered")}
              />
            </Field>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <Field label="Date of the fraud">
              <input className={inputStyle} type="date" required value={form.fraud_date} onChange={set("fraud_date")} />
            </Field>
            <Field label="Told the bank" hint="Leave empty if not yet">
              <input className={inputStyle} type="date" value={form.bank_report_date} onChange={set("bank_report_date")} />
            </Field>
            <Field label="Reported to 1930" hint="Or cybercrime.gov.in">
              <input className={inputStyle} type="date" value={form.portal_report_date} onChange={set("portal_report_date")} />
            </Field>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="The account belongs to">
              <select className={inputStyle} value={form.person} onChange={set("person")}>
                <option value="individual">A person</option>
                <option value="sole_proprietor">A sole proprietor</option>
                <option value="company">A company or firm</option>
              </select>
            </Field>
            <Field label="Compensated under this scheme before">
              <select className={inputStyle} value={form.compensated_before} onChange={set("compensated_before")}>
                <option value="no">No</option>
                <option value="yes">Yes</option>
                <option value="not_sure">Not sure</option>
              </select>
            </Field>
            <Field label="Where the money went">
              <select className={inputStyle} value={form.abroad} onChange={set("abroad")}>
                <option value="no">Within India</option>
                <option value="yes">To another country</option>
              </select>
            </Field>
            <Field label="Type of bank">
              <select className={inputStyle} value={form.bank_type} onChange={set("bank_type")}>
                <option value="commercial">Commercial bank</option>
                <option value="other">Small finance, payments, regional rural or local area bank</option>
              </select>
            </Field>
          </div>

          {error && (
            <Notice tone="bad" role="alert">
              {error}
            </Notice>
          )}
          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" disabled={busy}>
              Check my case
            </Button>
            <Button kind="quiet" onClick={() => setForm(EXAMPLE)}>
              Fill in the example
            </Button>
          </div>
        </form>
      </div>

      <section aria-live="polite" className="flex flex-col gap-6">
        <h2 ref={resultHeading} tabIndex={-1} className="text-small font-medium text-ink-2">
          {answer ? "Your estimate" : "Example: Rs 40,000 lost after sharing an OTP, reported on day 2"}
        </h2>
        {shown && <Result answer={shown} full={answer !== null} />}
      </section>
      {answer && <Details result={answer.result} />}
    </div>
  );
}

function Result({ answer: { form, result }, full }: { answer: Answer; full: boolean }) {
  const d = result.decision;
  const showDays = d.outcome !== "OUT_OF_SCOPE" && (d.conditions.length > 0 || form.what_happened === "third_party_breach");
  return (
    <>
      <Passbook decision={d} heading={result.title} reason={result.reason} />
      {showDays && (
        <div className="rounded-card border border-line bg-surface p-5">
          <p className="mb-3 font-medium">Reported within 5 calendar days</p>
          <DayRuler
            fraud={form.fraud_date}
            reports={[
              { label: "Told the bank", date: form.bank_report_date || null },
              { label: "Reported to 1930 or the portal", date: form.portal_report_date || null },
            ]}
          />
          {d.assumptions[0] && (
            <p className="mt-3 text-small text-ink-3">
              <Linked>{d.assumptions[0]}</Linked>
            </p>
          )}
        </div>
      )}
      {full && <NextSteps result={result} />}
    </>
  );
}

function NextSteps({ result }: { result: CheckResult }) {
  return (
    <div className="flex flex-col gap-3">
      <h3 className="text-section">What to do next</h3>
      <ol className="flex list-decimal flex-col gap-2 pl-5 marker:font-mono marker:text-small marker:text-ink-3">
        {result.next_steps.map((s) => (
          <li key={s}>
            <Linked>{s}</Linked>
          </li>
        ))}
      </ol>
      {result.respond_by && (
        <p>
          Your bank must answer by <strong className="font-medium">{day(result.respond_by)}</strong> <Linked>[76Q]</Linked>
        </p>
      )}
      {result.assumed.map((a) => (
        <Notice key={a}>
          <Linked>{a}</Linked>
        </Notice>
      ))}
    </div>
  );
}

/** The full reasoning, below the form and the estimate. */
function Details({ result }: { result: CheckResult }) {
  const { conditions } = result.decision;
  return (
    <div className="grid items-start gap-x-16 gap-y-10 border-t border-line pt-10 lg:col-span-2 lg:grid-cols-2">
      {conditions.length > 0 && (
        <section>
          <h2 className="mb-3 text-section">The eight conditions</h2>
          <Conditions items={conditions} open={{ word: "Assumed", detail: "Your bank has to establish this" }} />
        </section>
      )}
      <section>
        <h2 className="mb-3 text-section">The rules behind this</h2>
        <ParagraphList ids={result.paragraphs.map((p) => p.id)} paragraphs={result.paragraphs} />
      </section>
    </div>
  );
}
