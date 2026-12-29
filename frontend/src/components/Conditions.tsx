/** The eight conditions for compensation, each with its result in words as well as an icon. */
import { Check, CircleHelp, X } from "lucide-react";
import type { Condition } from "../types";
import { Cite } from "./Citation";

export function Conditions({ items }: { items: Condition[] }) {
  return (
    <ul className="flex flex-col divide-y divide-line">
      {items.map((c) => {
        const [Icon, colour, word] =
          c.passed === true
            ? ([Check, "text-accent", "Met"] as const)
            : c.passed === false
              ? ([X, "text-bad", "Not met"] as const)
              : ([CircleHelp, "text-warn", "Not known"] as const);
        return (
          <li key={c.key} className="grid grid-cols-[1rem_1fr_auto] gap-x-3 py-2.5 first:pt-0">
            <Icon size={16} strokeWidth={1.5} className={`mt-1 ${colour}`} aria-hidden />
            <div>
              <p>
                {c.label} <Cite id={c.para} />
              </p>
              <p className="text-small text-ink-2">{c.detail}</p>
            </div>
            <span className={`mt-0.5 text-small ${colour}`}>{word}</span>
          </li>
        );
      })}
    </ul>
  );
}
