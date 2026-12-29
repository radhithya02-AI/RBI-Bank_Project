/** The five-day window drawn as a ruler. Day 0 is the fraud, and day 5 is the last day that counts. */
import { day, daysBetween } from "../format";

interface Report {
  label: string;
  date: string | null;
  unknown?: boolean;
}

const CELLS = [0, 1, 2, 3, 4, 5, 6];

function describe(report: Report, fraud: string): string {
  if (!report.date) return report.unknown ? "Not known" : "Not reported";
  return `Day ${daysBetween(fraud, report.date)}, ${day(report.date)}`;
}

export function DayRuler({ fraud, reports }: { fraud: string; reports: Report[] }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="grid grid-cols-[repeat(7,minmax(0,1fr))] gap-1" aria-hidden>
        {CELLS.map((n) => (
          <div key={n} className={`flex h-14 flex-col justify-between rounded-tag p-1 ${n < 6 ? "bg-accent-soft" : "bg-raised"}`}>
            <span className="font-mono text-label text-ink-2">{n < 6 ? n : "6+"}</span>
            <span className="flex gap-1">
              {reports.map((r, i) => {
                const at = r.date ? daysBetween(fraud, r.date) : -1;
                if (Math.min(at, 6) !== n) return null;
                const colour = n < 6 ? "bg-accent border-accent" : "bg-bad border-bad";
                return <span key={r.label} className={`size-3 rounded-tag border-2 ${colour} ${i ? "bg-surface" : ""}`} />;
              })}
            </span>
          </div>
        ))}
      </div>
      <dl className="flex flex-col gap-1 text-small">
        <div className="flex justify-between gap-4">
          <dt className="text-ink-2">Day 0, the fraud</dt>
          <dd className="font-mono tabular-nums">{day(fraud)}</dd>
        </div>
        {reports.map((r, i) => {
          const late = !r.date || daysBetween(fraud, r.date) > 5;
          return (
            <div key={r.label} className="flex justify-between gap-4">
              <dt className="flex items-center gap-2 text-ink-2">
                <span aria-hidden className={`size-3 rounded-tag border-2 border-ink-2 ${i ? "" : "bg-ink-2"}`} />
                {r.label}
              </dt>
              <dd className={`font-mono tabular-nums ${late ? "text-bad" : ""}`}>{describe(r, fraud)}</dd>
            </div>
          );
        })}
      </dl>
    </div>
  );
}
