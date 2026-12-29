/** Turns raw values into the words and numbers shown on screen. */
import type { Category, Choice, Outcome, Status } from "./types";

/** "40000.00" becomes "40,000" and "8500.50" becomes "8,500.50", with Indian digit groups. */
export function figure(amount: string): string {
  const [whole = "0", paise = ""] = amount.replace("-", "").split(".");
  const grouped = BigInt(whole).toLocaleString("en-IN");
  const cents = paise.padEnd(2, "0").slice(0, 2);
  return (amount.startsWith("-") ? "-" : "") + grouped + (cents === "00" ? "" : `.${cents}`);
}

export function rupees(amount: string): string {
  return `Rs ${figure(amount)}`;
}

export function isZero(amount: string): boolean {
  return Number(amount) === 0;
}

/** "2027-02-03" or "2027-02-03T10:15:00" becomes "3 Feb 2027". */
export function day(value: string): string {
  const [y, m, d] = value.slice(0, 10).split("-").map(Number);
  return new Date(Date.UTC(y ?? 0, (m ?? 1) - 1, d)).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function time(value: string): string {
  return value.slice(11, 16);
}

export function daysBetween(from: string, to: string): number {
  return Math.round((Date.parse(to.slice(0, 10)) - Date.parse(from.slice(0, 10))) / 86_400_000);
}

export const CATEGORY: Record<Category, string> = {
  customer_negligence: "Customer negligence",
  bank_negligence: "Bank negligence",
  third_party_breach: "Third-party breach",
  coercion: "Forced or threatened",
  unclear: "Not clear yet",
};

export const CHOICE: Record<Choice, string> = {
  rules: "Follow the rules",
  waive: "Waive the customer's liability [76P]",
  customer_liable: "Find the customer liable [76S]",
  split_after_report: "Bank bears the loss after the report [76O]",
};

export const STATUS: Record<Status, string> = {
  new: "New",
  working: "Agent working",
  waiting_officer: "Needs an officer",
  waiting_customer: "Waiting for customer",
  closed: "Closed",
  manual: "Handled by hand",
};

export const OUTCOME: Record<Outcome, string> = {
  ELIGIBLE: "Compensation due",
  NOT_ELIGIBLE: "No compensation",
  ZERO_LIABILITY: "Full reversal",
  OFFICER_REVIEW: "Officer decides",
  OUT_OF_SCOPE: "Not covered",
};

export const CHANNEL: Record<string, string> = { upi: "UPI", card: "Card", netbanking: "Net banking", atm: "ATM" };
