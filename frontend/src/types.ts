/** The shapes of data that come from the API. Money arrives as text, so it is never rounded. */

export type Category = "customer_negligence" | "bank_negligence" | "third_party_breach" | "coercion" | "unclear";
export type Outcome = "ELIGIBLE" | "NOT_ELIGIBLE" | "ZERO_LIABILITY" | "OFFICER_REVIEW" | "OUT_OF_SCOPE";
export type Choice = "rules" | "waive" | "customer_liable" | "split_after_report";
export type Status = "new" | "working" | "waiting_officer" | "waiting_customer" | "closed" | "manual";

export interface Paragraph {
  id: string;
  title: string;
  text: string;
  url: string;
}
export type Paragraphs = Record<string, Paragraph>;

export interface Condition {
  key: string;
  label: string;
  passed: boolean | null;
  detail: string;
  para: string;
}

export interface Step {
  label: string;
  detail: string;
  amount: string;
  para: string;
}

export interface Funding {
  rbi: string;
  customer_bank: string;
  beneficiary_bank: string;
  beneficiary_split: { bank: string; amount: string }[];
}

export interface Decision {
  outcome: Outcome;
  reason: string;
  compensation: string;
  reversal: string;
  funding: Funding | null;
  recovery: { new_compensation: string; extra_to_customer: string; returned: Funding } | null;
  conditions: Condition[];
  steps: Step[];
  citations: string[];
  missing: string[];
  assumptions: string[];
}

export interface CheckResult {
  decision: Decision;
  title: string;
  reason: string;
  paragraphs: Paragraph[];
  next_steps: string[];
  report_by: string;
  respond_by: string | null;
  assumed: string[];
}

export interface CaseSummary {
  number: string;
  title: string;
  customer: string;
  received_at: string;
  respond_by: string;
  days_left: number;
  status: Status;
  gross: string | null;
  outcome: Outcome | null;
}

export interface Payment {
  id: string;
  at: string;
  amount: string;
  channel: string;
  payee: string;
  beneficiary_bank: string | null;
  cross_border: boolean;
  after_report: boolean;
  sms: "delivered" | "not_delivered" | "not_required" | "unknown";
}

export interface Signal {
  side: "bank" | "customer" | "third_party" | "coercion" | "unclear";
  text: string;
  source: string;
  para: string;
}

export interface AgentResult {
  evidence: {
    payments: Payment[];
    signals: Signal[];
    gross: string;
    loss_after_report: string;
    recovery_before: string;
    ncrp_known: boolean;
    ncrp_on: string | null;
    prior_compensation: boolean | null;
    prior_claims: { paid_on: string; amount: string; bank: string }[];
    missing: string[];
  };
  found: { id: string; score: number }[];
  suggestion: { category: Category; evidence_for: string[]; evidence_against: string[] };
  decision: Decision;
  draft: { letter: string; written_by: "template" | "model" | "officer" };
  check_log: { attempt: number; problems: string[] }[];
  warnings: string[];
  modes: Record<string, string>;
}

export interface TimelineEvent {
  at: string;
  actor: string;
  action: string;
  detail: string;
}

export interface CaseDetail extends CaseSummary {
  account: string;
  account_id: string;
  complaint: string;
  question: string | null;
  result: AgentResult | null;
  final: {
    decided_on: string;
    category: Category | null;
    choice: Choice;
    note: string;
    letter: string | null;
    letter_edited: boolean;
    decision: Decision | null;
  } | null;
  timeline: TimelineEvent[];
  words: { outcomes: Record<Outcome, string>; reasons: Record<string, string>; facts: Record<string, string> };
  paragraphs: Paragraphs;
}

export interface OfficerInput {
  action: "approve" | "reject" | "ask";
  category: Category | null;
  choice: Choice;
  bona_fide: boolean | null;
  prior_compensation: boolean | null;
  ncrp_answer: "yes" | "no" | null;
  ncrp_on: string | null;
  letter: string | null;
  note: string;
}

export interface Preview {
  decision: Decision;
  letter: string;
  paragraphs: Paragraphs;
}
