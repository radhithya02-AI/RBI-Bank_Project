/** The finished case: the approved calculation and the letter that was sent. */
import { CATEGORY, CHOICE, day } from "../format";
import type { CaseDetail } from "../types";
import { Linked } from "./Citation";
import { Passbook } from "./Passbook";
import { Card, Notice } from "./ui";

export function FinalAnswer({ c, final }: { c: CaseDetail; final: NonNullable<CaseDetail["final"]> }) {
  const d = final.decision;
  if (!d) {
    return (
      <Notice role="status">
        The draft was rejected on {day(final.decided_on)} and the case is handled by hand. Note: {final.note}
      </Notice>
    );
  }
  return (
    <div className="grid items-start gap-6 lg:grid-cols-2">
      <Passbook decision={d} heading={c.words.outcomes[d.outcome]} reason={c.words.reasons[d.reason] ?? ""} />
      <Card title="Approved by an officer" aside={day(final.decided_on)}>
        <p className="mb-4 text-small text-ink-2">
          {final.category && CATEGORY[final.category]}. {CHOICE[final.choice]}.{final.letter_edited && " Letter checked again on approval."}
          {final.note && ` Note: ${final.note}`}
        </p>
        <p className="text-small whitespace-pre-line">
          <Linked>{final.letter ?? ""}</Linked>
        </p>
      </Card>
    </div>
  );
}
