"use client";

import { Menu, MessageCircle } from "lucide-react";
import Link from "next/link";

import { buttonClassName, LinkButton } from "@/components/ui";
import { WHATSAPP_URL } from "@/lib/site";

const NAV_LINKS = [
  { href: "#modules", label: "Modules" },
  { href: "#how-it-works", label: "How it works" },
  { href: "#pricing", label: "Pricing" },
  { href: "#faq", label: "FAQ" },
];

export function LandingHeader() {
  return (
    <header className="sticky top-0 z-30 border-b border-border/80 bg-background/90 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-4 px-4 md:px-6">
        <Link
          href="/"
          className="flex items-center gap-3 rounded-(--radius) focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70 focus-visible:ring-offset-2"
          aria-label="ProDukan home"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-(--radius) bg-accent text-sm font-bold text-accent-foreground">
            PD
          </span>
          <span className="leading-tight">
            <span className="block text-sm font-semibold tracking-tight text-foreground">
              ProDukan
            </span>
            <span className="block text-[11px] uppercase tracking-[0.16em] text-foreground/70">
              Shop workspace
            </span>
          </span>
        </Link>

        <nav
          aria-label="Primary"
          className="hidden items-center gap-7 text-sm text-foreground/70 md:flex"
        >
          {NAV_LINKS.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="rounded-sm transition-colors hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70 focus-visible:ring-offset-2"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          {WHATSAPP_URL ? (
            <a
              href={WHATSAPP_URL}
              target="_blank"
              rel="noopener noreferrer"
              className={buttonClassName("ghost", "sm")}
            >
              <MessageCircle className="mr-1.5 h-4 w-4" aria-hidden />
              WhatsApp
            </a>
          ) : null}
          <LinkButton href="/login" variant="ghost" size="sm">
            Sign in
          </LinkButton>
          <LinkButton href="/signup" size="sm">
            Create shop account
          </LinkButton>
        </div>

        <details className="relative md:hidden">
          <summary
            className="flex h-10 w-10 cursor-pointer list-none items-center justify-center rounded-(--radius) border border-border bg-surface text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70"
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" aria-hidden />
          </summary>
          <nav
            aria-label="Mobile"
            className="absolute right-0 top-12 w-64 rounded-(--radius) border border-border bg-surface p-3 text-sm shadow-[0_24px_70px_-30px_rgba(0,0,0,0.45)]"
          >
            <div className="flex flex-col">
              {NAV_LINKS.map((link) => (
                <a
                  key={link.href}
                  href={link.href}
                  onClick={(event) => {
                    event.currentTarget.closest("details")?.removeAttribute("open");
                  }}
                  className="rounded-(--radius) px-3 py-2.5 text-foreground/80 hover:bg-muted hover:text-foreground"
                >
                  {link.label}
                </a>
              ))}
            </div>
            <div className="mt-2 space-y-2 border-t border-border pt-3">
              {WHATSAPP_URL ? (
                <a
                  href={WHATSAPP_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={`${buttonClassName("outline", "sm")} w-full`}
                >
                  <MessageCircle className="mr-1.5 h-4 w-4" aria-hidden />
                  WhatsApp
                </a>
              ) : null}
              <LinkButton href="/login" variant="outline" size="sm" className="w-full">
                Sign in
              </LinkButton>
              <LinkButton href="/signup" size="sm" className="w-full">
                Create shop account
              </LinkButton>
            </div>
          </nav>
        </details>
      </div>
    </header>
  );
}
