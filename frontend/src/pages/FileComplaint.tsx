/** The customer's side: pick a made-up customer and payment, and describe the fraud. */
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { api, message, useApi } from "../api";
import { Button, Field, inputStyle, Loading, Notice, Option, PageTitle } from "../components/ui";
import { CHANNEL, day, rupees } from "../format";

interface Customer {
  name: string;
  account_id: string;
  kind: string;
  last4: string;
}

interface PaymentRow {
  id: string;
  at: string;
  amount: string;
  payee: string;
  channel: string;
  first_time_payee: boolean;
}

export function FileComplaint() {
  const { data: customers, error } = useApi<Customer[]>("/demo/customers");
  const [account, setAccount] = useState("");

  return (
    <div className="max-w-2xl">
      <PageTitle sub="Pretend to be one of the made-up customers. Your complaint goes to the agent, and then to the officer queue">
        File a complaint
      </PageTitle>
      {error && <Notice tone="bad">{error}</Notice>}
      {!customers && !error && <Loading />}
      {customers && (
        <div className="flex flex-col gap-6">
          <Field label="Customer">
            <select className={inputStyle} value={account} onChange={(e) => setAccount(e.target.value)}>
              <option value="">Choose a customer</option>
              {customers.map((c) => (
                <option key={c.account_id} value={c.account_id}>
                  {c.name}, {c.kind} ending {c.last4}
                </option>
              ))}
            </select>
          </Field>
          {account && <ComplaintForm key={account} account={account} />}
        </div>
      )}
    </div>
  );
}

function ComplaintForm({ account }: { account: string }) {
  const { data: payments, error: loadError } = useApi<PaymentRow[]>(`/demo/accounts/${account}/payments`);
  const [picked, setPicked] = useState<string[]>([]);
  const [text, setText] = useState("");
  const [ncrp, setNcrp] = useState("unknown");
  const [ncrpOn, setNcrpOn] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!picked.length) {
      setError("Choose at least one payment");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const { number } = await api<{ number: string }>("/demo/cases", {
        account_id: account,
        transaction_ids: picked,
        text,
        ncrp_answer: ncrp,
        ncrp_on: ncrp === "yes" && ncrpOn ? ncrpOn : null,
      });
      await navigate(`/demo/complaint/${number}`);
    } catch (problem) {
      setError(message(problem));
      setBusy(false);
    }
  }

  if (loadError) return <Notice tone="bad">{loadError}</Notice>;
  if (!payments) return <Loading />;
  return (
    <form onSubmit={submit} className="flex flex-col gap-6">
      <fieldset>
        <legend className="mb-2 text-small font-medium">Which payments were not genuine?</legend>
        <div className="flex max-h-80 flex-col gap-2 overflow-y-auto rounded-card border border-line bg-raised p-2">
          {payments.map((p) => (
            <Option
              key={p.id}
              type="checkbox"
              checked={picked.includes(p.id)}
              onChange={(e) => setPicked(e.target.checked ? [...picked, p.id] : picked.filter((id) => id !== p.id))}
              label={
                <span className="flex justify-between gap-4">
                  <span>{p.payee}</span>
                  <span className="font-mono tabular-nums">{rupees(p.amount)}</span>
                </span>
              }
              detail={`${day(p.at)}, ${CHANNEL[p.channel] ?? p.channel}${p.first_time_payee ? ", new payee" : ""}`}
            />
          ))}
        </div>
      </fieldset>

      <Field label="What happened?" hint="English or Tanglish is fine. Do not type a real OTP, PIN, card or account number">
        <textarea
          className={`${inputStyle} min-h-32 py-2`}
          required
          minLength={10}
          maxLength={3000}
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
      </Field>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Reported to 1930 or cybercrime.gov.in?">
          <select className={inputStyle} value={ncrp} onChange={(e) => setNcrp(e.target.value)}>
            <option value="unknown">Not sure</option>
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
      <Button type="submit" disabled={busy} className="self-start">
        Send complaint
      </Button>
    </form>
  );
}
