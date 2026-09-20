import {
  ArrowDown,
  ArrowRight,
  Check,
  FileDown,
  MessageCircle,
} from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import {
  LANDING_FAQ,
  LANDING_FEATURES,
  LANDING_STEPS,
  SHOP_TYPES,
} from "@/components/landing/content";
import { LandingHeader } from "@/components/landing/landing-header";
import { LandingJsonLd } from "@/components/landing/landing-jsonld";
import { ProductShowcase } from "@/components/landing/product-showcase";
import { ScrollReveal } from "@/components/landing/scroll-reveal";
import { SectionHeading } from "@/components/landing/section-heading";
import { buttonClassName, LinkButton } from "@/components/ui";
import { cn } from "@/lib/cn";
import { WHATSAPP_URL } from "@/lib/site";

const darkButtonClassName =
  "inline-flex h-12 items-center justify-center rounded-(--radius) bg-background px-6 text-base font-medium text-foreground transition-colors hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-background/70 focus-visible:ring-offset-2 focus-visible:ring-offset-foreground";

const darkOutlineClassName =
  "inline-flex h-12 items-center justify-center rounded-(--radius) border border-background/30 px-6 text-base font-medium text-background transition-colors hover:bg-background/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-background/70 focus-visible:ring-offset-2 focus-visible:ring-offset-foreground";

const BENTO_SPANS = [
  "md:col-span-3",
  "md:col-span-3",
  "md:col-span-2",
  "md:col-span-2",
  "md:col-span-2",
  "md:col-span-6",
];

function WhatsAppAction({
  className,
  label = "Ask on WhatsApp",
  variant = "outline",
}: {
  className?: string;
  label?: string;
  variant?: "solid" | "outline";
}) {
  if (!WHATSAPP_URL) {
    return null;
  }

  return (
    <a
      href={WHATSAPP_URL}
      target="_blank"
      rel="noopener noreferrer"
      className={cn(buttonClassName(variant, "lg"), className)}
    >
      <MessageCircle className="mr-2 h-4 w-4" aria-hidden />
      {label}
    </a>
  );
}


function BentoVisual({ index }: { index: number }) {
  if (index === 0) {
    return (
      <div className="mt-5 space-y-2" aria-hidden>
        {["Stock in", "Stock out", "Low stock"].map((label, itemIndex) => (
          <div
            key={label}
            className="flex items-center justify-between rounded-(--radius) border border-border bg-background/70 px-3 py-2 font-mono text-[9px] uppercase tracking-[0.14em] text-foreground/65"
          >
            <span>{label}</span>
            <span className={itemIndex === 2 ? "text-accent" : "text-foreground/65"}>
              {itemIndex === 2 ? "Alert" : "Recorded"}
            </span>
          </div>
        ))}
      </div>
    );
  }

  if (index === 1) {
    return (
      <div className="mt-5 rounded-(--radius) border border-border bg-background/70 p-3" aria-hidden>
        <div className="flex items-center justify-between font-mono text-[9px] uppercase tracking-[0.14em] text-foreground/65">
          <span>Order</span>
          <span>Server total</span>
        </div>
        <div className="mt-2 space-y-1.5 text-xs text-foreground/65">
          {["Line item", "Quantity", "Payment method"].map((row) => (
            <div key={row} className="flex items-center justify-between border-b border-border/70 pb-1.5 last:border-0 last:pb-0">
              <span>{row}</span>
              <span className="font-mono text-[9px] text-foreground/65">set</span>
            </div>
          ))}
          <div className="flex items-center justify-between pt-1 text-foreground">
            <span>Calculated by ProDukan</span>
            <span aria-hidden>→</span>
          </div>
        </div>
      </div>
    );
  }

  if (index === 2) {
    return (
      <div className="mt-5 flex flex-wrap gap-2" aria-hidden>
        {["Period open", "Paid", "Pending"].map((label) => (
          <span
            key={label}
            className="rounded-full border border-border bg-background/70 px-3 py-1 font-mono text-[9px] uppercase tracking-[0.14em] text-foreground/65"
          >
            {label}
          </span>
        ))}
      </div>
    );
  }

  if (index === 3) {
    return (
      <div className="mt-5 rounded-(--radius) border border-border bg-background/70 p-3" aria-hidden>
        <svg viewBox="0 0 220 48" className="h-12 w-full text-accent" fill="none">
          <path
            d="M2 40 L26 36 L50 38 L74 30 L98 33 L122 22 L146 26 L170 15 L194 19 L218 8"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <div className="mt-2 flex items-center justify-between font-mono text-[9px] uppercase tracking-[0.14em] text-foreground/65">
          <span>Date range</span>
          <span>CSV / PDF</span>
        </div>
      </div>
    );
  }

  if (index === 4) {
    return (
      <div className="mt-5 overflow-hidden rounded-(--radius) border border-border bg-background/70" aria-hidden>
        <div className="flex items-center gap-1 border-b border-border px-2 py-1.5">
          <span className="h-1.5 w-1.5 rounded-full bg-foreground/20" />
          <span className="h-1.5 w-1.5 rounded-full bg-foreground/20" />
          <span className="h-1.5 w-1.5 rounded-full bg-foreground/20" />
          <span className="ml-2 truncate font-mono text-[9px] tracking-[0.1em] text-foreground/65">
            yourshop.produkan.app
          </span>
        </div>
        <div className="space-y-2 p-3">
          <div className="h-2 w-2/3 rounded-full bg-muted" />
          <div className="h-2 w-1/2 rounded-full bg-muted" />
          <div className="flex gap-1.5 pt-1">
            <span className="h-7 w-10 rounded border border-border bg-surface" />
            <span className="h-7 w-10 rounded border border-border bg-surface" />
            <span className="h-7 w-10 rounded border border-border bg-surface" />
          </div>
        </div>
      </div>
    );
  }

  return null;
}

function PlanCheck({ inverse = false }: { inverse?: boolean }) {
  return (
    <Check
      className={`mt-0.5 h-4 w-4 shrink-0 ${inverse ? "text-background/55" : "text-accent"}`}
      aria-hidden
    />
  );
}

export function MarketingHome() {
  const year = new Date().getFullYear();

  return (
    <div className="landing-paper relative min-h-screen overflow-x-clip bg-background text-foreground">
      <span className="scroll-progress" aria-hidden />
      <LandingJsonLd />
      <ScrollReveal />

      <aside
        aria-label="Announcement"
        className="border-b border-background/10 bg-foreground text-background"
      >
        <div className="mx-auto flex w-full max-w-7xl items-center justify-end gap-3 px-4 py-2.5 sm:justify-between md:px-6">
          <p className="hidden font-mono text-[10px] uppercase tracking-[0.18em] text-background/70 sm:block">
            Built for Pakistani shop counters
          </p>
          <a
            href="#pricing"
            className="inline-flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-[0.18em] text-background transition-colors hover:text-background/70"
          >
            See what is included
            <ArrowRight className="h-3 w-3" aria-hidden />
          </a>
        </div>
      </aside>

      <LandingHeader />

      <main>
        <section className="relative overflow-hidden border-b border-border">
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 opacity-[0.35]"
            style={{
              backgroundImage:
                "linear-gradient(to right, rgba(23,21,15,0.07) 1px, transparent 1px), linear-gradient(to bottom, rgba(23,21,15,0.07) 1px, transparent 1px)",
              backgroundSize: "56px 56px",
              maskImage: "linear-gradient(to bottom, black 0%, transparent 82%)",
              WebkitMaskImage: "linear-gradient(to bottom, black 0%, transparent 82%)",
            }}
          />
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 top-0 h-[680px]"
            style={{
              background:
                "radial-gradient(55% 55% at 50% 0%, color-mix(in srgb, var(--accent) 14%, transparent) 0%, transparent 72%)",
            }}
          />

          <div className="relative mx-auto grid w-full max-w-7xl gap-12 px-4 pb-12 pt-12 md:px-6 lg:grid-cols-[1.02fr_1fr] lg:items-center lg:pb-16 lg:pt-20">
            <div data-reveal>
              <p className="flex items-center gap-3 font-mono text-[11px] font-semibold uppercase tracking-[0.24em] text-accent">
                <span className="h-px w-8 bg-accent" aria-hidden />
                Shop software for Pakistan
              </p>
              <h1 className="mt-5 text-5xl font-semibold leading-[0.96] tracking-[-0.045em] text-foreground sm:text-6xl lg:text-7xl">
                Your shop,
                <br />
                <span className="text-foreground/65">running from one screen.</span>
              </h1>
              <p className="mt-6 max-w-xl text-base leading-7 text-foreground/70 md:text-lg">
                Stock, sales, payroll, staff access, reports, and your shop page.
                Built for shop owners who are done with notebooks and scattered
                messages.
              </p>

              <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                <LinkButton href="/signup" size="lg">
                  Create shop account
                  <ArrowRight className="ml-2 h-4 w-4" aria-hidden />
                </LinkButton>
                <Link
                  href="#how-it-works"
                  className="inline-flex h-12 items-center justify-center rounded-(--radius) border border-foreground/30 bg-surface px-6 text-base font-medium text-foreground transition-colors hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70 focus-visible:ring-offset-2"
                >
                  See how it works
                </Link>
              </div>

              <ul className="mt-8 grid gap-2 text-sm text-foreground/65 sm:grid-cols-2">
                {[
                  "No card needed to create an account",
                  "Runs on a phone, tablet, or computer",
                  "Role-checked access for your team",
                  "CSV and PDF reports",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <Check className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
                    {item}
                  </li>
                ))}
              </ul>
            </div>

            <div className="relative pb-6" data-reveal data-delay="1">
              <div
                aria-hidden
                className="absolute -inset-3 rotate-[1.5deg] rounded-[calc(var(--radius)+6px)] border border-border bg-muted/70"
              />
              <div className="relative overflow-hidden rounded-[calc(var(--radius)+4px)] border border-foreground/15 bg-[#101010] p-2 shadow-[0_36px_90px_-42px_rgba(23,21,15,0.65)]">
                <div className="flex items-center gap-1.5 px-2 py-2">
                  <span className="h-2 w-2 rounded-full bg-white/20" aria-hidden />
                  <span className="h-2 w-2 rounded-full bg-white/20" aria-hidden />
                  <span className="h-2 w-2 rounded-full bg-white/20" aria-hidden />
                  <span className="ml-2 truncate font-mono text-[10px] uppercase tracking-[0.16em] text-white/60">
                    ProDukan / Owner dashboard
                  </span>
                </div>
                <Image
                  src="/images/landing/dashboard-v2.jpg"
                  alt="ProDukan owner dashboard with stock, orders, payroll, and sales trend"
                  width={1440}
                  height={920}
                  priority
                  sizes="(max-width: 1024px) 100vw, 46vw"
                  className="h-auto w-full rounded-[4px]"
                />
              </div>

              <div className="absolute -bottom-1 left-4 rounded-(--radius) border border-border bg-surface px-4 py-3 shadow-[0_18px_50px_-30px_rgba(23,21,15,0.6)]">
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-foreground/65">
                  Live stock ledger
                </p>
                <p className="mt-0.5 text-sm font-medium text-foreground">
                  Every change recorded.
                </p>
              </div>

              <div className="absolute -top-4 right-2 hidden rounded-(--radius) border border-border bg-surface px-4 py-3 shadow-[0_18px_50px_-30px_rgba(23,21,15,0.6)] sm:block">
                <p className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.16em] text-foreground/65">
                  <FileDown className="h-3.5 w-3.5 text-accent" aria-hidden />
                  Reports ready
                </p>
                <p className="mt-0.5 text-sm font-medium text-foreground">CSV and PDF export</p>
              </div>
            </div>
          </div>

          <div className="relative mx-auto flex w-full max-w-7xl items-center gap-3 px-4 pb-6 md:px-6">
            <span className="h-8 w-px bg-border" aria-hidden />
            <span className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.2em] text-foreground/65">
              <ArrowDown className="h-3.5 w-3.5" aria-hidden />
              Scroll to look inside
            </span>
          </div>
        </section>

        <div className="landing-marquee-wrap overflow-hidden border-b border-border bg-surface/60" aria-hidden>
          <div className="landing-marquee flex w-max">
            {[0, 1].map((group) => (
              <ul
                key={group}
                className="flex shrink-0 items-center gap-8 py-4 pr-8 font-mono text-[10px] uppercase tracking-[0.2em] text-foreground/65 sm:text-[11px]"
              >
                {SHOP_TYPES.map((type) => (
                  <li key={`${group}-${type}`} className="flex items-center gap-8">
                    <span>{type}</span>
                    <span className="h-1 w-1 rounded-full bg-accent" />
                  </li>
                ))}
              </ul>
            ))}
          </div>
        </div>
        <p className="sr-only">
          Built for kiryana and general stores, medical stores, mobile and
          electronics, clothing and footwear, and wholesale counters.
        </p>

        <section id="modules" className="scroll-mt-20 border-b border-border">
          <div className="mx-auto w-full max-w-7xl px-4 py-16 md:px-6 md:py-24">
            <div data-reveal>
              <SectionHeading
                eyebrow="01 — Product"
                title="Look inside before you sign up."
                description="Click through the real workspace. These are screens from the product, not a concept mockup."
              />
            </div>
            <div className="mt-10" data-reveal>
              <ProductShowcase />
            </div>
          </div>
        </section>

        <section className="border-b border-border bg-surface/50">
          <div className="mx-auto w-full max-w-7xl px-4 py-16 md:px-6 md:py-24">
            <div data-reveal>
              <SectionHeading
                eyebrow="02 — Everything in one place"
                title="Built around the counter, not a spreadsheet."
                description="Each module is part of the same shop workspace, so stock, sales, payroll, and reports stay connected instead of being copied between tools."
              />
            </div>

            <div className="mt-10 grid gap-4 md:grid-cols-6">
              {LANDING_FEATURES.map((feature, index) => {
                const Icon = feature.icon;
                const isInk = index === LANDING_FEATURES.length - 1;
                const points = (
                  <ul
                    className={
                      isInk
                        ? "grid gap-2 text-sm text-background/70 sm:grid-cols-2"
                        : "space-y-1.5 text-sm text-foreground/65"
                    }
                  >
                    {feature.points.map((point) => (
                      <li key={point} className="flex items-start gap-2">
                        <PlanCheck inverse={isInk} />
                        {point}
                      </li>
                    ))}
                  </ul>
                );

                return (
                  <article
                    key={feature.title}
                    className={cn(
                      "group relative overflow-hidden rounded-(--radius) border p-6 transition-all duration-300",
                      BENTO_SPANS[index],
                      isInk
                        ? "border-foreground bg-foreground text-background"
                        : "border-border bg-background/60 text-foreground hover:-translate-y-1 hover:border-accent/40 hover:shadow-[0_24px_60px_-40px_rgba(23,21,15,0.55)]",
                    )}
                    data-reveal
                    data-delay={String(index % 3)}
                  >
                    <div className="flex items-start justify-between gap-4">
                      <span
                        className={cn(
                          "flex h-10 w-10 items-center justify-center rounded-(--radius) border",
                          isInk
                            ? "border-background/20 bg-background/10 text-background"
                            : "border-border bg-surface text-accent",
                        )}
                      >
                        <Icon className="h-5 w-5" aria-hidden />
                      </span>
                      <span
                        className={cn(
                          "font-mono text-[10px] tracking-[0.18em]",
                          isInk ? "text-background/65" : "text-foreground/65",
                        )}
                      >
                        0{index + 1}
                      </span>
                    </div>

                    {isInk ? (
                      <div className="mt-5 grid gap-6 md:grid-cols-[0.9fr_1.1fr] md:items-start">
                        <div>
                          <h3 className="text-lg font-semibold tracking-tight">{feature.title}</h3>
                          <p className="mt-2 max-w-md text-sm leading-6 text-background/70">
                            {feature.description}
                          </p>
                        </div>
                        {points}
                      </div>
                    ) : (
                      <>
                        <h3 className="mt-4 text-base font-semibold tracking-tight">
                          {feature.title}
                        </h3>
                        <p className="mt-2 text-sm leading-6 text-foreground/65">
                          {feature.description}
                        </p>
                        <BentoVisual index={index} />
                        <div className="mt-4">{points}</div>
                      </>
                    )}
                  </article>
                );
              })}
            </div>
          </div>
        </section>

        <section id="how-it-works" className="scroll-mt-20 border-b border-border">
          <div className="mx-auto grid w-full max-w-7xl gap-12 px-4 py-16 md:px-6 md:py-24 lg:grid-cols-[0.8fr_1.2fr]">
            <div className="self-start lg:sticky lg:top-24" data-reveal>
              <SectionHeading
                eyebrow="03 — How it works"
                title="From signup to the first sale."
                description="No setup project, no training week. Create the workspace, add the basics, and start recording the day."
              />

              <ol className="mt-8 space-y-3">
                {LANDING_STEPS.map((step, index) => (
                  <li
                    key={step.title}
                    className="flex items-center gap-4 rounded-(--radius) border border-border bg-surface px-4 py-3"
                  >
                    <span className="font-mono text-xs text-accent">
                      0{index + 1}
                    </span>
                    <span className="text-sm font-medium text-foreground">{step.title}</span>
                  </li>
                ))}
              </ol>

              <div className="mt-6 rounded-(--radius) border border-border bg-background/60 p-5">
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-foreground/65">
                  What you need to start
                </p>
                <p className="mt-2 text-sm leading-6 text-foreground/65">
                  A shop name, the products you sell, and an email address. You can
                  add the rest as you go.
                </p>
              </div>
            </div>

            <div className="space-y-5">
              {LANDING_STEPS.map((step, index) => (
                <article
                  key={step.title}
                  className="rounded-(--radius) border border-border bg-surface p-6"
                  data-reveal
                >
                  <div className="flex items-center justify-between gap-4">
                    <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-foreground/65">
                      Step 0{index + 1}
                    </span>
                    <span className="h-2 w-2 rounded-full bg-accent" aria-hidden />
                  </div>
                  <h3 className="mt-4 text-xl font-semibold tracking-tight text-foreground">
                    {step.title}
                  </h3>
                  <p className="mt-2 max-w-xl text-sm leading-6 text-foreground/65">
                    {step.description}
                  </p>

                  {index === 1 ? (
                    <Image
                      src="/images/landing/inventory-v2.jpg"
                      alt="ProDukan inventory screen used while adding products and stock"
                      width={1440}
                      height={920}
                      sizes="(max-width: 1024px) 100vw, 52vw"
                      className="mt-5 h-auto w-full rounded-(--radius) border border-border"
                    />
                  ) : null}

                  {index === 2 ? (
                    <Image
                      src="/images/landing/reports-v2.jpg"
                      alt="ProDukan reports screen used to review sales and stock"
                      width={1440}
                      height={920}
                      sizes="(max-width: 1024px) 100vw, 52vw"
                      className="mt-5 h-auto w-full rounded-(--radius) border border-border"
                    />
                  ) : null}

                  {index === 0 ? (
                    <ul className="mt-5 grid gap-2 sm:grid-cols-3">
                      {["Shop name", "Product list", "Team emails"].map((item) => (
                        <li
                          key={item}
                          className="rounded-(--radius) border border-border bg-background/60 px-3 py-2 font-mono text-[10px] uppercase tracking-[0.14em] text-foreground/65"
                        >
                          {item}
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="pricing" className="scroll-mt-20 border-b border-border bg-surface/50">
          <div className="mx-auto w-full max-w-7xl px-4 py-16 md:px-6 md:py-24">
            <div data-reveal>
              <SectionHeading
                eyebrow="04 — Pricing"
                title="Straightforward pricing, shared directly."
                description="We match the plan to the modules your shop uses. Ask for the current pricing and we will help you choose. No card is needed to create an account."
              />
            </div>

            <div className="mt-10 grid gap-5 lg:grid-cols-2">
              <div
                className="rounded-(--radius) border border-border bg-background/60 p-6 md:p-8"
                data-reveal
              >
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-foreground/65">
                  Core
                </p>
                <h3 className="mt-3 text-2xl font-semibold tracking-tight text-foreground">
                  Core operations
                </h3>
                <p className="mt-2 max-w-md text-sm leading-6 text-foreground/65">
                  For a shop that wants stock, sales, payroll, and reports in one place.
                </p>
                <ul className="mt-6 space-y-2.5 text-sm text-foreground/70">
                  {[
                    "Inventory and stock ledger",
                    "Sales orders and cancellation",
                    "Employee roster and payroll",
                    "Reports with CSV and PDF export",
                    "Owner, manager, and staff roles",
                  ].map((item) => (
                    <li key={item} className="flex items-start gap-2">
                      <PlanCheck />
                      {item}
                    </li>
                  ))}
                </ul>
                <div className="mt-7">
                  {WHATSAPP_URL ? (
                    <WhatsAppAction label="Ask for pricing" className="w-full" />
                  ) : (
                    <LinkButton href="/signup" className="w-full">
                      Create shop account
                    </LinkButton>
                  )}
                </div>
              </div>

              <div
                className="relative overflow-hidden rounded-(--radius) border border-foreground bg-foreground p-6 text-background md:p-8"
                data-reveal
                data-delay="1"
              >
                <div
                  aria-hidden
                  className="pointer-events-none absolute -right-20 -top-24 h-56 w-56 rounded-full bg-background/10 blur-2xl"
                />
                <div className="relative flex items-center justify-between gap-3">
                  <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-background/65">
                    Core + shop page
                  </p>
                  <span className="rounded-full border border-background/25 px-2.5 py-1 font-mono text-[9px] uppercase tracking-[0.14em] text-background/70">
                    Most shops
                  </span>
                </div>
                <h3 className="relative mt-3 text-2xl font-semibold tracking-tight">
                  Operations + shop page
                </h3>
                <p className="relative mt-2 max-w-md text-sm leading-6 text-background/70">
                  Everything in Core, plus a public page for your shop on its own subdomain.
                </p>
                <ul className="relative mt-6 space-y-2.5 text-sm text-background/70">
                  {[
                    "Everything in Core operations",
                    "Shop page on your own link",
                    "Your shop name and branding",
                    "Product catalog from inventory",
                    "Editable page content",
                  ].map((item) => (
                    <li key={item} className="flex items-start gap-2">
                      <PlanCheck inverse />
                      {item}
                    </li>
                  ))}
                </ul>
                <div className="relative mt-7">
                  {WHATSAPP_URL ? (
                    <a
                      href={WHATSAPP_URL}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={cn(darkButtonClassName, "w-full")}
                    >
                      <MessageCircle className="mr-2 h-4 w-4" aria-hidden />
                      Ask for pricing
                    </a>
                  ) : (
                    <Link href="/signup" className={cn(darkButtonClassName, "w-full")}>
                      Create shop account
                      <ArrowRight className="ml-2 h-4 w-4" aria-hidden />
                    </Link>
                  )}
                </div>
              </div>
            </div>

            <div
              className="mt-6 flex flex-col gap-4 rounded-(--radius) border border-border bg-background/60 p-5 sm:flex-row sm:items-center sm:justify-between"
              data-reveal
            >
              <div>
                <h3 className="text-base font-semibold text-foreground">
                  Not sure which plan fits?
                </h3>
                <p className="mt-1 text-sm text-foreground/65">
                  Tell us how your shop works and we will point you to the right setup.
                </p>
              </div>
              <div className="flex flex-col gap-2 sm:flex-row">
                {WHATSAPP_URL ? (
                  <WhatsAppAction label="Talk on WhatsApp" />
                ) : (
                  <LinkButton href="/signup">Create shop account</LinkButton>
                )}
                <LinkButton href="#faq" variant="outline">
                  Read the FAQ
                </LinkButton>
              </div>
            </div>

            <p className="mt-4 text-xs text-foreground/65">
              Prices are shared directly while we onboard shops. No payment is taken
              on this page.
            </p>
          </div>
        </section>

        <section id="faq" className="scroll-mt-20 border-b border-border">
          <div className="mx-auto grid w-full max-w-7xl gap-10 px-4 py-16 md:px-6 md:py-24 lg:grid-cols-[0.8fr_1.2fr]">
            <div className="self-start lg:sticky lg:top-24" data-reveal>
              <SectionHeading
                eyebrow="05 — FAQ"
                title="Questions shop owners ask before signing up."
              />

              <div className="mt-8 rounded-(--radius) border border-border bg-surface p-5">
                <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-foreground/65">
                  Still unsure?
                </p>
                <p className="mt-2 text-sm leading-6 text-foreground/65">
                  Ask us about your shop type, the modules you need, or how staff
                  access works.
                </p>
                {WHATSAPP_URL ? (
                  <WhatsAppAction label="Talk on WhatsApp" className="mt-4 w-full" />
                ) : (
                  <LinkButton href="/signup" className="mt-4 w-full">
                    Create shop account
                  </LinkButton>
                )}
              </div>
            </div>

            <div>
              {LANDING_FAQ.map((faq, index) => (
                <details
                  key={faq.question}
                  className="group border-b border-border py-5 first:border-t"
                  open={index === 0}
                  data-reveal
                >
                  <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-left text-base font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70">
                    {faq.question}
                    <span
                      aria-hidden
                      className="font-mono text-lg text-accent transition-transform group-open:rotate-45"
                    >
                      +
                    </span>
                  </summary>
                  <p className="mt-3 max-w-2xl text-sm leading-6 text-foreground/65">
                    {faq.answer}
                  </p>
                </details>
              ))}
            </div>
          </div>
        </section>

        <section className="relative overflow-hidden bg-foreground text-background">
          <div
            aria-hidden
            className="pointer-events-none absolute inset-0 opacity-20"
            style={{
              backgroundImage:
                "linear-gradient(to right, rgba(248,245,236,0.14) 1px, transparent 1px), linear-gradient(to bottom, rgba(248,245,236,0.14) 1px, transparent 1px)",
              backgroundSize: "56px 56px",
              maskImage: "radial-gradient(60% 60% at 50% 50%, black, transparent)",
              WebkitMaskImage: "radial-gradient(60% 60% at 50% 50%, black, transparent)",
            }}
          />
          <div className="relative mx-auto grid w-full max-w-7xl gap-10 px-4 py-16 md:px-6 lg:grid-cols-[1fr_auto] lg:items-center lg:py-24">
            <div data-reveal>
              <p className="font-mono text-[10px] uppercase tracking-[0.24em] text-background/55">
                Start with the shop you have
              </p>
              <h2 className="mt-3 max-w-2xl text-3xl font-semibold tracking-tight md:text-5xl">
                Put the notebook down.
                <br />
                Open one clean workspace.
              </h2>
              <p className="mt-4 max-w-xl text-sm leading-6 text-background/65">
                Create your shop account, add what you sell, and record your first
                sale today.
              </p>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row lg:flex-col" data-reveal data-delay="1">
              <Link href="/signup" className={darkButtonClassName}>
                Create shop account
                <ArrowRight className="ml-2 h-4 w-4" aria-hidden />
              </Link>
              {WHATSAPP_URL ? (
                <a
                  href={WHATSAPP_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={darkOutlineClassName}
                >
                  <MessageCircle className="mr-2 h-4 w-4" aria-hidden />
                  Ask on WhatsApp
                </a>
              ) : (
                <Link href="/login" className={darkOutlineClassName}>
                  Sign in
                </Link>
              )}
            </div>
          </div>

          <div className="relative border-t border-background/10">
            <div className="mx-auto flex w-full max-w-7xl flex-wrap gap-x-6 gap-y-2 px-4 py-4 font-mono text-[9px] uppercase tracking-[0.2em] text-background/65 md:px-6">
              <span>Stock</span>
              <span>Sales</span>
              <span>Payroll</span>
              <span>Reports</span>
              <span>Staff access</span>
              <span>Shop page</span>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border bg-background">
        <div className="mx-auto w-full max-w-7xl px-4 pt-12 md:px-6">
          <div className="grid gap-10 pb-10 md:grid-cols-[1.4fr_1fr_1fr]">
            <div>
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-(--radius) bg-accent text-sm font-bold text-accent-foreground">
                  PD
                </span>
                <span className="text-sm font-semibold tracking-tight text-foreground">
                  ProDukan
                </span>
              </div>
              <p className="mt-4 max-w-sm text-sm leading-6 text-foreground/65">
                A browser-based workspace for stock, sales, payroll, staff access,
                reports, and your shop page. Built for shops in Pakistan.
              </p>
            </div>

            <div>
              <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.2em] text-foreground/70">
                Product
              </p>
              <ul className="mt-4 space-y-2 text-sm text-foreground/70">
                <li><a href="#modules" className="hover:text-foreground">Product tour</a></li>
                <li><a href="#how-it-works" className="hover:text-foreground">How it works</a></li>
                <li><a href="#pricing" className="hover:text-foreground">Pricing</a></li>
                <li><a href="#faq" className="hover:text-foreground">FAQ</a></li>
              </ul>
            </div>

            <div>
              <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.2em] text-foreground/70">
                Account
              </p>
              <ul className="mt-4 space-y-2 text-sm text-foreground/70">
                <li><Link href="/signup" className="hover:text-foreground">Create shop account</Link></li>
                <li><Link href="/login" className="hover:text-foreground">Sign in</Link></li>
                <li><Link href="/privacy" className="hover:text-foreground">Privacy</Link></li>
                {WHATSAPP_URL ? (
                  <li>
                    <a href={WHATSAPP_URL} target="_blank" rel="noopener noreferrer" className="hover:text-foreground">
                      WhatsApp
                    </a>
                  </li>
                ) : null}
              </ul>
            </div>
          </div>
        </div>

        <div className="overflow-hidden border-t border-border">
          <div className="mx-auto w-full max-w-7xl px-4 pb-8 md:px-6">
            <p
              aria-hidden
              className="select-none whitespace-nowrap text-5xl font-semibold leading-[0.85] tracking-[-0.07em] text-foreground/50 md:text-8xl"
            >
              ProDukan
            </p>
          </div>
        </div>

        <div className="border-t border-border">
          <div className="mx-auto flex w-full max-w-7xl flex-col gap-2 px-4 py-5 text-xs text-foreground/65 md:flex-row md:items-center md:justify-between md:px-6">
            <p>© {year} ProDukan. All rights reserved.</p>
            <p>Built for shop counters in Pakistan.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
