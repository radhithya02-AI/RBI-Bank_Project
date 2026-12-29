/** What this is, what it is not, and where the rules are unclear. */
import { useApi } from "../api";
import { Cite, ParagraphList } from "../components/Citation";
import { Loading, Notice, PageTitle } from "../components/ui";
import type { Paragraph } from "../types";

const UNCLEAR: { topic: string; how: string; para: string }[] = [
  { topic: "How to count 5 calendar days", how: "We treat the day of the fraud as day 0, so day 5 still counts", para: "76T" },
  { topic: "The word 'loss amount' in the funding table", how: "We use the net loss, because RBI's first example does", para: "76T(2)" },
  { topic: "The last day of the scheme", how: "31 December 2027 counts. 1 January 2028 goes to an officer", para: "76U" },
  { topic: "Payments made under threat", how: "The definition includes them, but the liability rules do not name them. An officer decides", para: "4(15A)" },
  { topic: "A third-party breach reported late", how: "It depends on each bank's own policy. An officer decides", para: "76M" },
  { topic: "Loss partly before and partly after the report", how: "The bank bears the later part. An officer confirms how the rest is treated", para: "76O" },
  { topic: "Evidence that conflicts", how: "The bank has to prove fault, so an officer decides", para: "76K" },
];

export function About() {
  const { data, error } = useApi<{ source_name: string; paragraphs: Paragraph[] }>("/paragraphs");
  return (
    <div className="max-w-3xl">
      <PageTitle sub="An open-source demo that helps a bank officer handle online-fraud complaints under RBI's 2027 rules">
        About this demo
      </PageTitle>
      <div className="flex flex-col gap-10">
        <section className="flex flex-col gap-3">
          <h2 className="text-section">Who does what</h2>
          <p>
            The agent reads the complaint, collects records and drafts a letter. Ordinary code calculates every amount and date. A
            bank officer approves every decision, because the bank has to prove who was at fault <Cite id="76K" />
          </p>
          <p>
            In offline mode, which is the default, no AI model is used at all. A set of word patterns reads the complaint and a
            standard letter is filled in.
          </p>
        </section>
        <section className="flex flex-col gap-3">
          <h2 className="text-section">What it is not</h2>
          <p>
            It is not a bank, not legal advice, and not connected to or approved by RBI. Every customer, account and payment is made
            up. No lawyer has reviewed our reading of the rules. Small finance, payments, regional rural and local area banks are not
            covered <Cite id="3(2)" />
          </p>
        </section>
        <section className="flex flex-col gap-3">
          <h2 className="text-section">Where the rules are unclear</h2>
          <p>We list our assumptions here and show them next to each result.</p>
          <dl className="flex flex-col divide-y divide-line">
            {UNCLEAR.map((u) => (
              <div key={u.topic} className="py-3 first:pt-0">
                <dt className="font-medium">
                  {u.topic} <Cite id={u.para} />
                </dt>
                <dd className="text-ink-2">{u.how}</dd>
              </div>
            ))}
          </dl>
        </section>
        <section className="flex flex-col gap-3">
          <h2 className="text-section">Your data</h2>
          <p>
            The public check saves nothing. In the bank demo, a random cookie keeps your cases apart from other visitors. Anything that
            looks like a card number, account number, OTP, PIN or password is hidden before it is saved.
          </p>
        </section>
        <section className="flex flex-col gap-3">
          <h2 className="text-section">The rules in simple words</h2>
          {data && <p className="text-ink-2">{data.source_name}</p>}
          {error && <Notice tone="bad">{error}</Notice>}
          {!data && !error && <Loading />}
          {data && <ParagraphList ids={data.paragraphs.map((p) => p.id)} paragraphs={data.paragraphs} />}
        </section>
        <p className="text-small text-ink-3">
          The visual design was guided by{" "}
          <a className="underline underline-offset-4" href="https://github.com/heydamir/unslop" target="_blank" rel="noreferrer">
            unslop by Damir Sokolovsky
          </a>
          , CC BY 4.0
        </p>
      </div>
    </div>
  );
}
