/** The calculation, printed like a page of a bank passbook. This is the main moment on every result. */
import { figure, isZero } from "../format";
import type { Decision } from "../types";
import { Cite } from "./Citation";

interface Props {
  decision: Decision;
  heading: string;
  reason: string;
  note?: string; // for example "Provisional until you approve"
}

export function Passbook({ decision, heading, reason, note }: Props) {
  const { steps } = decision;
  return (
    <div className="overflow-hidden rounded-card border border-line bg-surface shadow-slip">
      <div className="flex flex-col gap-1 border-b border-line px-5 py-4">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4">
          <p className="text-section font-medium">{heading}</p>
          {note && <p className="text-small text-ink-3">{note}</p>}
        </div>
        <p className="text-small text-ink-2">{reason}</p>
      </div>
      {steps.length > 0 && (
        <table className="w-full border-collapse font-mono text-small tabular-nums">
          <caption className="sr-only">The calculation, step by step</caption>
          <thead>
            <tr className="border-b border-line text-left text-label text-ink-3">
              <th className="py-2 pr-2 pl-5 font-normal">Particulars</th>
              <th className="border-l border-margin px-2 py-2 font-normal">Para</th>
              <th className="py-2 pr-5 pl-2 text-right font-normal">Rs</th>
            </tr>
          </thead>
          <tbody>
            {steps.map((s, i) => {
              const last = i === steps.length - 1;
              return (
                <tr key={s.label} className={last ? "border-t-4 border-double border-ink" : "border-b border-line"}>
                  <th scope="row" className={`py-2.5 pr-2 pl-5 text-left ${last ? "font-medium" : "font-normal"}`}>
                    {s.label}
                    {s.detail && <span className="block font-sans text-label font-normal text-ink-3">{s.detail}</span>}
                  </th>
                  <td className="border-l border-margin px-2">
                    <Cite id={s.para} />
                  </td>
                  <td className={`pr-5 pl-2 text-right whitespace-nowrap ${last ? "text-title font-medium text-accent" : ""}`}>
                    {figure(s.amount)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      {!isZero(decision.reversal) && decision.outcome !== "ZERO_LIABILITY" && (
        <p className="flex items-baseline justify-between gap-4 border-t border-line px-5 py-3 font-mono text-small tabular-nums">
          <span>
            Lost after the report, returned by the bank <Cite id="76O" />
          </span>
          <span className="text-section font-medium text-accent">{figure(decision.reversal)}</span>
        </p>
      )}
      <Funding decision={decision} />
    </div>
  );
}

function Funding({ decision }: { decision: Decision }) {
  const f = decision.funding;
  if (!f) return null;
  const rows: [string, string][] = [
    ["RBI", f.rbi],
    ["Customer's bank", f.customer_bank],
    ...(f.beneficiary_split.length > 1
      ? f.beneficiary_split.map((b): [string, string] => [`Receiving bank, ${b.bank}`, b.amount])
      : ([["Receiving bank", f.beneficiary_bank]] as [string, string][])),
  ];
  return (
    <div className="border-t border-line px-5 py-4">
      <p className="mb-2 text-small">
        Who pays it <Cite id="76T(2)" />
      </p>
      <dl className="flex flex-col gap-1 font-mono text-small tabular-nums">
        {rows
          .filter(([, amount]) => !isZero(amount))
          .map(([who, amount]) => (
            <div key={who} className="flex justify-between gap-4">
              <dt className="text-ink-2">{who}</dt>
              <dd>{figure(amount)}</dd>
            </div>
          ))}
      </dl>
    </div>
  );
}
