/** What the bank's records show, and whose fault each point suggests. */
import { CHANNEL, day, isZero, rupees, time } from "../format";
import type { AgentResult, Payment, Signal } from "../types";
import { Cite } from "./Citation";
import { DayRuler } from "./DayRuler";
import { Card, Notice } from "./ui";

const SIDE: Record<Signal["side"], string> = {
  bank: "Points to the bank",
  customer: "Points to the customer",
  third_party: "Points to a third party",
  coercion: "Points to a threat",
  unclear: "Does not settle it",
};

const SMS: Record<Payment["sms"], string> = {
  delivered: "SMS delivered",
  not_delivered: "No SMS delivered",
  not_required: "SMS not required",
  unknown: "SMS log not available",
};

export function Evidence({ result, received }: { result: AgentResult; received: string }) {
  const e = result.evidence;
  const first = e.payments[0];
  return (
    <Card title="Evidence" aside="From the bank's records">
      <div className="flex flex-col gap-6">
        {e.missing.length > 0 && <Notice tone="warn">Missing: {e.missing.join(", ")}</Notice>}
        <ul className="flex flex-col divide-y divide-line">
          {e.payments.map((p) => (
            <li key={p.id} className="flex justify-between gap-4 py-2.5 first:pt-0">
              <span>
                {p.payee}
                <span className="block text-small text-ink-2">
                  {day(p.at)}, {time(p.at)}, {CHANNEL[p.channel] ?? p.channel}
                  {p.beneficiary_bank && `, to ${p.beneficiary_bank}`}
                  {p.cross_border && ", abroad"}
                </span>
                <span className={`block text-small ${p.sms === "not_delivered" ? "text-bad" : "text-ink-2"}`}>
                  {SMS[p.sms]}
                  {p.after_report && ", taken after the report"}
                </span>
              </span>
              <span className="font-mono whitespace-nowrap tabular-nums">{rupees(p.amount)}</span>
            </li>
          ))}
        </ul>
        {!isZero(e.recovery_before) && <p>{rupees(e.recovery_before)} was already returned</p>}
        {first && (
          <DayRuler
            fraud={first.at}
            reports={[
              { label: "Told the bank", date: received },
              { label: "Reported to 1930 or the portal", date: e.ncrp_on, unknown: !e.ncrp_known },
            ]}
          />
        )}
        <ul className="flex flex-col divide-y divide-line">
          {e.signals.map((s) => (
            <li key={s.text} className="flex flex-col py-2.5 last:pb-0">
              <span>{s.text}</span>
              <span className="text-small text-ink-2">
                {SIDE[s.side]}, {s.source.toLowerCase()} <Cite id={s.para} />
              </span>
            </li>
          ))}
        </ul>
        {e.prior_claims.map((p) => (
          <Notice key={p.paid_on} tone="warn">
            {rupees(p.amount)} was paid by {p.bank} on {day(p.paid_on)} to this customer or a joint holder
          </Notice>
        ))}
      </div>
    </Card>
  );
}
