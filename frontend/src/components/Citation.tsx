/** Paragraph numbers. Each one links to RBI's own text, and the list explains it in simple words. */
import { ExternalLink } from "lucide-react";
import type { Paragraph, Paragraphs } from "../types";

export const RBI_SOURCE = "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543";

export function Cite({ id, title }: { id: string; title?: string }) {
  return (
    <a
      href={RBI_SOURCE}
      target="_blank"
      rel="noreferrer"
      title={title}
      aria-label={`Paragraph ${id} in RBI's text, opens in a new tab`}
      className="rounded-tag bg-raised px-1 font-mono text-label whitespace-nowrap text-accent underline decoration-line-strong underline-offset-2 hover:decoration-accent"
    >
      {id}
    </a>
  );
}

/** Text with paragraph numbers in square brackets, such as "Explain why [76S]", with each number as a link. */
export function Linked({ children }: { children: string }) {
  return children.split(/\[([0-9]+[A-Z]*(?:\([0-9A-Z]+\))*)\]/).map((part, i) => (i % 2 ? <Cite key={i} id={part} /> : part));
}

export function ParagraphList({ ids, paragraphs }: { ids: string[]; paragraphs: Paragraphs | Paragraph[] }) {
  const byId = Array.isArray(paragraphs) ? Object.fromEntries(paragraphs.map((p) => [p.id, p])) : paragraphs;
  return (
    <div className="flex flex-col gap-3">
      <dl className="flex flex-col divide-y divide-line">
        {ids.map((id) => {
          const p = byId[id];
          return p ? (
            <div key={id} className="grid grid-cols-[4.5rem_1fr] gap-x-3 py-3 first:pt-0">
              <dt>
                <Cite id={id} title={p.title} />
              </dt>
              <dd>
                <p className="font-medium">{p.title}</p>
                <p className="text-small text-ink-2">{p.text}</p>
              </dd>
            </div>
          ) : null;
        })}
      </dl>
      <a
        href={RBI_SOURCE}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-2 self-start text-small text-accent underline underline-offset-4"
      >
        Read the official text on rbi.org.in
        <ExternalLink size={16} strokeWidth={1.5} aria-hidden />
      </a>
      <p className="text-small text-ink-3">These are our summaries. If they differ from RBI's text, RBI's text is right.</p>
    </div>
  );
}
