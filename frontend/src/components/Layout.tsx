/** The frame around every page: the demo banner, the navigation and the footer. */
import { Menu, X } from "lucide-react";
import { useState, type ReactNode } from "react";
import { NavLink, useLocation } from "react-router";
import { useApi } from "../api";
import { day } from "../format";

const LINKS = [
  { to: "/", label: "Check" },
  { to: "/demo/complaint", label: "File a complaint" },
  { to: "/demo/queue", label: "Officer queue" },
  { to: "/demo/audit", label: "Audit log" },
  { to: "/about", label: "About" },
];

export interface Meta {
  live: boolean;
  demo_date: string;
}

export function Layout({ children }: { children: ReactNode }) {
  const { pathname } = useLocation();
  const { data: meta } = useApi<Meta>("/meta");
  const [openOn, setOpenOn] = useState<string | null>(null);
  const open = openOn === pathname; // the menu closes by itself on a new page
  const demo = pathname.startsWith("/demo");

  return (
    <div className={`flex min-h-dvh flex-col ${demo ? "bg-desk" : "bg-paper"}`}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-10 focus:bg-surface focus:p-3">
        Skip to the content
      </a>
      <p className="bg-ink px-4 py-2 text-center text-small text-surface" role="note">
        Independent demo. Synthetic data. Not legal advice. Not affiliated with RBI.
      </p>
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex min-h-14 max-w-7xl flex-wrap items-center justify-between gap-x-6 px-4 md:px-6">
          <NavLink to="/" className="flex min-h-11 items-center gap-2 text-lead font-semibold">
            <Mark />
            Fraud Claims Agent
          </NavLink>
          <button
            type="button"
            className="inline-flex size-11 items-center justify-center md:hidden"
            aria-expanded={open}
            aria-controls="menu"
            aria-label="Menu"
            onClick={() => setOpenOn(open ? null : pathname)}
          >
            {open ? <X size={18} strokeWidth={1.5} aria-hidden /> : <Menu size={18} strokeWidth={1.5} aria-hidden />}
          </button>
          <nav id="menu" aria-label="Main" className={`${open ? "flex" : "hidden"} w-full flex-col pb-3 md:flex md:w-auto md:flex-row md:gap-1 md:pb-0`}>
            {LINKS.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.to === "/"}
                className={({ isActive }) =>
                  `flex min-h-11 items-center rounded-control px-3 text-small transition-colors md:min-h-9 ${
                    isActive ? "bg-raised font-medium text-ink" : "text-ink-2 hover:text-ink"
                  }`
                }
              >
                {l.label}
              </NavLink>
            ))}
          </nav>
        </div>
        {demo && meta && (
          <div className="border-t border-line bg-desk">
            <p className="mx-auto flex max-w-7xl flex-wrap gap-x-6 px-4 py-2 text-small text-ink-2 md:px-6">
              <span>{meta.live ? "Live mode, an AI model reads and drafts" : "Offline mode, no AI model used"}</span>
              <span>Demo date {day(meta.demo_date)}</span>
              <span>Only you can see your demo cases</span>
            </p>
          </div>
        )}
      </header>
      <main id="main" className="mx-auto w-full max-w-7xl grow px-4 py-8 md:px-6 md:py-10">
        {children}
      </main>
      <footer className="border-t border-line">
        <p className="mx-auto max-w-7xl px-4 py-6 text-small text-ink-2 md:px-6">
          Lost money to fraud? Call 1930 or report at{" "}
          <a className="text-accent underline underline-offset-4" href="https://cybercrime.gov.in" target="_blank" rel="noreferrer">
            cybercrime.gov.in
          </a>
          . Never type a real account number, card number, OTP or PIN here.
        </p>
      </footer>
    </div>
  );
}

/** Three cells of the day ruler. The first one, the day of the fraud, is filled. */
function Mark() {
  return (
    <span aria-hidden className="flex gap-0.5">
      <span className="h-4 w-1.5 rounded-tag bg-accent" />
      <span className="h-4 w-1.5 rounded-tag bg-accent/30" />
      <span className="h-4 w-1.5 rounded-tag bg-accent/30" />
    </span>
  );
}
