/** Small building blocks shared by every page, so the same thing always looks the same. */
import { cloneElement, useEffect, useId, useRef, type ComponentProps, type ReactElement, type ReactNode } from "react";

const BUTTON = {
  primary: "bg-accent text-surface hover:bg-accent-deep",
  secondary: "border border-line-strong bg-surface text-ink hover:bg-raised",
  quiet: "text-accent underline-offset-4 hover:underline",
};

export function Button({ kind = "primary", className = "", ...rest }: ComponentProps<"button"> & { kind?: keyof typeof BUTTON }) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-control px-4 text-body font-medium transition-[background-color,transform] active:scale-[0.98] disabled:pointer-events-none disabled:opacity-50 ${BUTTON[kind]} ${className}`}
      {...rest}
    />
  );
}

export const inputStyle =
  "min-h-11 w-full rounded-control border border-line-strong bg-surface px-3 text-body text-ink disabled:bg-raised disabled:text-ink-3";

/** A labelled input. The hint is tied to the input, so screen readers read it after the label. */
export function Field({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactElement<{ "aria-describedby"?: string }> }) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1">
      <label className="flex flex-col gap-1">
        <span className="text-small font-medium">{label}</span>
        {hint ? cloneElement(children, { "aria-describedby": id }) : children}
      </label>
      {hint && (
        <p id={id} className="text-small text-ink-3">
          {hint}
        </p>
      )}
    </div>
  );
}

/** One choice in a list of radio buttons or tick boxes, large enough for a thumb. */
export function Option({ label, detail, ...rest }: ComponentProps<"input"> & { label: ReactNode; detail?: ReactNode }) {
  return (
    <label className="flex min-h-11 shrink-0 items-start gap-3 rounded-control border border-line bg-surface px-3 py-2.5 transition-colors hover:bg-raised has-checked:border-accent has-checked:bg-accent-soft has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent">
      <input {...rest} className="mt-1 size-4 shrink-0 accent-accent outline-none" />
      <span className="flex min-w-0 grow flex-col">
        <span>{label}</span>
        {detail && <span className="text-small text-ink-2">{detail}</span>}
      </span>
    </label>
  );
}

export function Card({ title, aside, children }: { title: string; aside?: ReactNode; children: ReactNode }) {
  return (
    <section className="rounded-card border border-line bg-surface p-5">
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h2 className="text-section">{title}</h2>
        {aside && <div className="text-small text-ink-3">{aside}</div>}
      </div>
      {children}
    </section>
  );
}

const TONE = {
  bad: "border-bad bg-bad-soft",
  warn: "border-warn bg-warn-soft",
  plain: "border-line-strong bg-raised",
};

export function Notice({ tone = "plain", children, ...rest }: { tone?: keyof typeof TONE; children: ReactNode } & ComponentProps<"div">) {
  return (
    <div className={`border-l-2 px-3 py-2 text-small text-ink ${TONE[tone]}`} {...rest}>
      {children}
    </div>
  );
}

export function Loading() {
  return (
    <p className="text-ink-2" role="status">
      Loading
    </p>
  );
}

/** The page heading. It takes focus on a new page, so screen readers announce where you are. */
export function PageTitle({ children, sub }: { children: string; sub?: ReactNode }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    document.title = `${children} | Fraud Claims Agent`;
    ref.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [children]);
  return (
    <header className="mb-6 flex flex-col gap-2">
      <h1 ref={ref} tabIndex={-1} className="text-title">
        {children}
      </h1>
      {sub && <div className="max-w-2xl text-ink-2">{sub}</div>}
    </header>
  );
}
