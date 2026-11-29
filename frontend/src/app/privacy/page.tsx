import type { Metadata } from "next";
import Link from "next/link";

import { WHATSAPP_URL } from "@/lib/site";

export const metadata: Metadata = {
  title: "Privacy",
  description:
    "How ProDukan stores, protects, and removes shop data.",
};

const SECTIONS = [
  {
    title: "What we store",
    body: "Your account name, email, password hash, and role. Your shop profile and the records you create: products, stock movements, sales, employees, payroll, website content, audit events, and notification history.",
  },
  {
    title: "Why we store it",
    body: "The data is used to run your shop workspace, keep records connected, enforce staff permissions, and produce the reports and exports you request. It is not used for advertising.",
  },
  {
    title: "How long we keep it",
    body: "Shop records stay while the shop is active. Audit and notification records are retained for up to 365 days. Pending signups and refresh tokens expire automatically. Application logs contain request metadata, not customer names or email bodies.",
  },
  {
    title: "Who can see it",
    body: "Access is scoped to your shop and checked against the person's role. Owners can see shop settings, team management, and the audit log. Managers can use inventory, sales, payroll, and reports. Staff can record sales and adjust stock. Another shop cannot query your records.",
  },
  {
    title: "Exports and deletion",
    body: "Owners and managers can export reports as CSV or PDF. To close a shop or remove its data, contact us from the owner account. We verify ownership, delete the shop's records, and record the action where possible.",
  },
  {
    title: "Security",
    body: "Passwords are stored as bcrypt hashes. Sessions use short-lived access tokens with rotating refresh tokens. Sensitive audit fields are redacted, and exports are role-checked.",
  },
];

export default function PrivacyPage() {
  return (
    <div className="landing-paper min-h-screen bg-background text-foreground">
      <main className="mx-auto w-full max-w-3xl px-4 py-12 md:px-6 md:py-20">
        <Link
          href="/"
          className="font-mono text-[11px] font-semibold uppercase tracking-[0.2em] text-accent hover:underline"
        >
          ← Back to ProDukan
        </Link>
        <h1 className="mt-6 text-4xl font-semibold tracking-tight md:text-5xl">
          Privacy and data
        </h1>
        <p className="mt-4 text-base leading-7 text-foreground/65">
          This page summarizes how ProDukan handles shop data. It is written for
          shop owners, not lawyers, and describes the product as it works today.
        </p>
        <p className="mt-2 font-mono text-xs uppercase tracking-[0.16em] text-foreground/65">
          Last updated 7 December 2026
        </p>

        <div className="mt-10 space-y-8">
          {SECTIONS.map((section) => (
            <section key={section.title}>
              <h2 className="text-lg font-semibold tracking-tight text-foreground">
                {section.title}
              </h2>
              <p className="mt-2 text-sm leading-7 text-foreground/65">
                {section.body}
              </p>
            </section>
          ))}
        </div>

        <div className="mt-10 rounded-(--radius) border border-border bg-surface p-5">
          <h2 className="text-base font-semibold text-foreground">Questions or deletion requests</h2>
          <p className="mt-2 text-sm leading-6 text-foreground/65">
            Contact us from the owner account, or message us directly.
          </p>
          {WHATSAPP_URL ? (
            <a
              href={WHATSAPP_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-4 inline-flex text-sm font-medium text-accent hover:underline"
            >
              Message ProDukan on WhatsApp
            </a>
          ) : (
            <p className="mt-3 text-sm text-foreground/65">
              Use the contact details provided when your shop was onboarded.
            </p>
          )}
        </div>

        <p className="mt-10 text-xs text-foreground/65">
          This summary does not replace a signed data-processing agreement where
          one is required.
        </p>
      </main>
    </div>
  );
}
