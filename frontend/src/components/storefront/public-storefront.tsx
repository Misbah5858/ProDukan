import { ExternalLink, MessageCircle, PhoneCall, Store } from "lucide-react";
import Image from "next/image";
import Link from "next/link";

import { LinkButton } from "@/components/ui";
import type { WebsiteConfig, WebsiteSection } from "@/types/website";

type StorefrontMode = "live" | "preview";

interface PublicStorefrontProps {
  config: WebsiteConfig;
  mode: StorefrontMode;
}

interface StorefrontUnavailableProps {
  shopSlug: string;
  mode: StorefrontMode;
}

function toWhatsAppUrl(phone: string | null): string | null {
  if (!phone) {
    return null;
  }

  const digits = phone.replace(/[^\d]/g, "");
  if (!digits) {
    return null;
  }

  return `https://wa.me/${digits}`;
}

function resolveLiveHost(config: WebsiteConfig): string {
  try {
    return new URL(config.live_url).host;
  } catch {
    return `${config.subdomain}.local`;
  }
}

function renderSection(section: WebsiteSection, index: number) {
  if (section.type === "products") {
    return (
      <article
        key={`${section.id}-${index}`}
        className="rounded-(--radius) border border-border bg-surface p-4"
      >
        <h3 className="text-lg font-semibold text-foreground">{section.title}</h3>
        {section.subtitle ? (
          <p className="mt-1 text-sm text-foreground/70">{section.subtitle}</p>
        ) : null}
        <ul className="mt-3 space-y-2">
          {section.product_names.map((productName) => (
            <li key={productName} className="text-sm text-foreground/85">
              - {productName}
            </li>
          ))}
        </ul>
      </article>
    );
  }

  if (section.type === "cta") {
    const isExternalHref =
      typeof section.cta_href === "string" &&
      (section.cta_href.startsWith("http://") || section.cta_href.startsWith("https://"));

    return (
      <article
        key={`${section.id}-${index}`}
        className="rounded-(--radius) border border-border bg-surface p-4"
      >
        <h3 className="text-lg font-semibold text-foreground">{section.title}</h3>
        {section.subtitle ? (
          <p className="mt-1 text-sm text-foreground/70">{section.subtitle}</p>
        ) : null}
        {section.content ? (
          <p className="mt-3 text-sm text-foreground/80">{section.content}</p>
        ) : null}

        {section.cta_label && section.cta_href ? (
          <a
            href={section.cta_href}
            target={isExternalHref ? "_blank" : undefined}
            rel={isExternalHref ? "noreferrer" : undefined}
            className="mt-3 inline-flex h-10 items-center rounded-(--radius) border border-border bg-background px-4 text-sm font-medium text-foreground"
          >
            {section.cta_label}
          </a>
        ) : null}
      </article>
    );
  }

  if (section.type === "image") {
    return (
      <article
        key={`${section.id}-${index}`}
        className="rounded-(--radius) border border-border bg-surface p-4"
      >
        <h3 className="text-lg font-semibold text-foreground">{section.title}</h3>
        {section.subtitle ? (
          <p className="mt-1 text-sm text-foreground/70">{section.subtitle}</p>
        ) : null}
        {section.image_url ? (
          <Image
            src={section.image_url}
            alt={section.image_alt ?? section.title}
            width={1200}
            height={800}
            loading="lazy"
            unoptimized
            className="mt-3 h-auto w-full rounded-(--radius) border border-border/70 object-cover"
          />
        ) : null}
        {section.content ? (
          <p className="mt-3 text-sm text-foreground/80">{section.content}</p>
        ) : null}
      </article>
    );
  }

  return (
    <article
      key={`${section.id}-${index}`}
      className="rounded-(--radius) border border-border bg-surface p-4"
    >
      <h3 className="text-lg font-semibold text-foreground">{section.title}</h3>
      {section.subtitle ? (
        <p className="mt-1 text-sm text-foreground/70">{section.subtitle}</p>
      ) : null}
      {section.content ? (
        <p className="mt-3 text-sm text-foreground/80">{section.content}</p>
      ) : null}
    </article>
  );
}

export function PublicStorefront({ config, mode }: PublicStorefrontProps) {
  const whatsappUrl = toWhatsAppUrl(config.contact_whatsapp);
  const liveHost = resolveLiveHost(config);

  return (
    <main className="min-h-screen bg-background px-4 py-6 text-foreground md:px-8 md:py-10">
      <div className="mx-auto flex w-full max-w-5xl flex-col gap-4">
        <header className="rounded-[calc(var(--radius)+8px)] border border-border bg-surface p-4 md:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="space-y-1">
              <p className="text-[11px] uppercase tracking-[0.2em] text-foreground/60">
                {mode === "preview" ? "Preview Mode" : "Live Storefront"}
              </p>
              <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">{config.website_title}</h1>
            </div>
            <span className="rounded-full border border-border bg-background px-3 py-1 text-xs uppercase tracking-[0.14em] text-foreground/70">
              {liveHost}
            </span>
          </div>
        </header>

        <section className="rounded-[calc(var(--radius)+8px)] border border-border bg-surface p-5 md:p-6">
          <p className="text-[11px] uppercase tracking-[0.18em] text-foreground/65">Now Serving</p>
          <h2 className="mt-2 max-w-3xl text-3xl font-semibold leading-tight md:text-5xl">
            {config.hero_title}
          </h2>
          <p className="mt-3 max-w-2xl text-sm text-foreground/80 md:text-base">{config.hero_subtitle}</p>
          <div className="mt-5 flex flex-wrap gap-2">
            <a
              href={`tel:${config.contact_phone}`}
              className="inline-flex h-10 items-center gap-2 rounded-(--radius) border border-border bg-background px-4 text-sm font-medium text-foreground"
            >
              <PhoneCall className="h-4 w-4" aria-hidden />
              Call {config.contact_phone}
            </a>
            {whatsappUrl ? (
              <a
                href={whatsappUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex h-10 items-center gap-2 rounded-(--radius) border border-border bg-background px-4 text-sm font-medium text-foreground"
              >
                <MessageCircle className="h-4 w-4" aria-hidden />
                WhatsApp Chat
              </a>
            ) : null}
          </div>
        </section>

        {config.sections.length > 0 ? (
          <section className="space-y-3">
            {config.sections.map((section, index) => renderSection(section, index))}
          </section>
        ) : null}

        <section className="grid gap-4 md:grid-cols-[1.3fr_1fr]">
          <article className="rounded-(--radius) border border-border bg-surface p-4 md:p-5">
            <p className="text-[11px] uppercase tracking-[0.17em] text-foreground/60">About This Shop</p>
            <p className="mt-2 text-sm leading-relaxed text-foreground/80 md:text-base">{config.about_text}</p>
          </article>

          <aside className="rounded-(--radius) border border-border bg-surface p-4 md:p-5">
            <p className="text-[11px] uppercase tracking-[0.17em] text-foreground/60">Contact</p>
            <div className="mt-3 space-y-2">
              <p className="flex items-center gap-2 text-sm text-foreground/85">
                <PhoneCall className="h-4 w-4" aria-hidden />
                {config.contact_phone}
              </p>
              {config.contact_whatsapp ? (
                <p className="flex items-center gap-2 text-sm text-foreground/85">
                  <MessageCircle className="h-4 w-4" aria-hidden />
                  {config.contact_whatsapp}
                </p>
              ) : null}
            </div>
          </aside>
        </section>

        <footer className="flex flex-wrap items-center justify-between gap-2 rounded-(--radius) border border-border bg-surface px-4 py-3 text-xs text-foreground/70">
          <p>Powered by ProDukan Website Module</p>
          {mode === "preview" ? (
            <Link
              href="/dashboard/website"
              className="inline-flex items-center gap-1 text-foreground transition-opacity hover:opacity-80"
            >
              <Store className="h-3.5 w-3.5" aria-hidden />
              Back to Website Editor
            </Link>
          ) : (
            <a
              href={config.live_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-foreground transition-opacity hover:opacity-80"
            >
              <ExternalLink className="h-3.5 w-3.5" aria-hidden />
              Open Canonical Link
            </a>
          )}
        </footer>
      </div>
    </main>
  );
}

export function StorefrontUnavailable({ shopSlug, mode }: StorefrontUnavailableProps) {
  return (
    <main className="grid min-h-screen place-items-center bg-background px-4 py-8">
      <section className="w-full max-w-xl rounded-[calc(var(--radius)+8px)] border border-border/80 bg-surface/90 p-6 md:p-8">
        <p className="text-xs uppercase tracking-[0.18em] text-foreground/60">Website Status</p>
        <h1 className="mt-2 text-2xl font-semibold text-foreground">Storefront is not live yet</h1>
        <p className="mt-3 text-sm text-foreground/75">
          {mode === "preview"
            ? `No published website was found for ${shopSlug}. Publish your website from the dashboard to preview it here.`
            : `No published website was found for ${shopSlug}. This subdomain will go live after the shop owner publishes.`}
        </p>

        <div className="mt-6 flex flex-wrap gap-3">
          <LinkButton href="/" variant="outline">
            Go to Main Website
          </LinkButton>
          <LinkButton href="/dashboard/website">Open Website Module</LinkButton>
        </div>
      </section>
    </main>
  );
}
