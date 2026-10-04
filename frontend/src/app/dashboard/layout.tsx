"use client";

import { ChevronLeft, ChevronRight, LogOut } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

import { useAuth } from "@/auth/AuthProvider";
import { AccessDenied } from "@/components/dashboard/access-denied";
import { WorkspaceIcon } from "@/components/dashboard/workspace-icons";
import { getVisibleNavGroups } from "@/components/dashboard/workspace-nav";
import { Button, Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui";
import { isPathForbidden } from "@/lib/access";
import { cn } from "@/lib/cn";
import { getStorefrontHost } from "@/lib/storefront";

const SIDEBAR_COLLAPSE_STORAGE_KEY = "produkan-dashboard-sidebar-collapsed";

function getInitials(fullName: string): string {
  const parts = fullName
    .split(" ")
    .map((part) => part.trim())
    .filter(Boolean)
    .slice(0, 2);

  if (parts.length === 0) {
    return "NA";
  }

  return parts.map((part) => part[0]?.toUpperCase() ?? "").join("");
}

interface DashboardLayoutProps {
  children: ReactNode;
}

export default function DashboardLayout({ children }: DashboardLayoutProps) {
  const pathname = usePathname();
  const router = useRouter();
  const { session, isAuthenticated, isHydrated, logout, isPending } = useAuth();
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState<boolean>(() => {
    if (typeof window === "undefined") {
      return false;
    }

    return window.localStorage.getItem(SIDEBAR_COLLAPSE_STORAGE_KEY) === "1";
  });

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }

    window.localStorage.setItem(
      SIDEBAR_COLLAPSE_STORAGE_KEY,
      isSidebarCollapsed ? "1" : "0",
    );
  }, [isSidebarCollapsed]);

  useEffect(() => {
    if (isHydrated && !isAuthenticated) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [isHydrated, isAuthenticated, pathname, router]);

  if (!isHydrated) {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-5xl items-center justify-center px-4 py-10">
        <Card className="w-full max-w-lg">
          <CardHeader>
            <CardTitle>Preparing Workspace</CardTitle>
            <CardDescription>Loading your dashboard session and navigation.</CardDescription>
          </CardHeader>
        </Card>
      </main>
    );
  }

  if (!isAuthenticated || !session) {
    return (
      <main className="mx-auto flex min-h-screen w-full max-w-5xl items-center justify-center px-4 py-10">
        <Card className="w-full max-w-lg">
          <CardHeader>
            <CardTitle>Session Required</CardTitle>
            <CardDescription>
              Session is not active. Redirecting to sign-in; use links below if it does not navigate automatically.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-3">
            <Link
              href={`/login?next=${encodeURIComponent(pathname)}`}
              className="inline-flex h-10 items-center justify-center rounded-(--radius) bg-accent px-4 text-sm font-medium text-accent-foreground"
            >
              Sign In
            </Link>
            <Link
              href="/signup"
              className="inline-flex h-10 items-center justify-center rounded-(--radius) border border-border px-4 text-sm font-medium text-foreground"
            >
              Sign Up
            </Link>
          </CardContent>
        </Card>
      </main>
    );
  }

  const websiteAddress = getStorefrontHost(session.shop.slug);
  const shouldShowDashboardHeader = pathname === "/dashboard";
  const visibleNavGroups = getVisibleNavGroups(session.user.role);
  const mobileNavItems = visibleNavGroups.flatMap((group) => group.items);
  const isForbidden = isPathForbidden(pathname, session.user.role);

  return (
    <div className="min-h-screen bg-background">
      <div className="mx-auto flex w-full max-w-375 gap-4 px-3 py-4 md:px-6 md:py-6">
        <aside
          className={cn(
            "hidden shrink-0 rounded-[calc(var(--radius)+10px)] border border-border/80 bg-surface/90 shadow-[0_24px_60px_-32px_rgba(0,0,0,0.85)] backdrop-blur md:sticky md:top-4 md:flex md:h-[calc(100dvh-2rem)] md:max-h-[calc(100dvh-2rem)] md:flex-col",
            isSidebarCollapsed ? "w-20 p-3" : "w-80 p-4",
          )}
        >
          <div className="rounded-[calc(var(--radius)+6px)] border border-border/80 bg-background/80 p-3">
            <div className="flex items-center justify-between gap-2">
              {isSidebarCollapsed ? (
                <div className="grid h-9 w-9 place-items-center rounded-full bg-accent/20 text-accent">
                  <WorkspaceIcon iconKey="overview" className="h-4 w-4" />
                </div>
              ) : (
                <div>
                  <p className="text-xs uppercase tracking-[0.18em] text-foreground/65">
                    Workspace
                  </p>
                  <h2 className="mt-1 text-lg font-semibold text-foreground">
                    Shop Panel
                  </h2>
                </div>
              )}

              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="h-9 w-9 rounded-full p-0"
                title={isSidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
                onClick={() => setIsSidebarCollapsed((previousValue) => !previousValue)}
              >
                {isSidebarCollapsed ? (
                  <ChevronRight className="h-4 w-4" aria-hidden />
                ) : (
                  <ChevronLeft className="h-4 w-4" aria-hidden />
                )}
                <span className="sr-only">
                  {isSidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
                </span>
              </Button>
            </div>

            {!isSidebarCollapsed ? (
              <p className="mt-2 text-sm text-foreground/70">
                {session.shop.name}
              </p>
            ) : null}
          </div>

          <nav className="mt-4 flex-1 space-y-4 overflow-y-auto pr-1">
            {visibleNavGroups.map((group) => (
              <section key={group.title} className="space-y-2">
                <h3
                  className={cn(
                    "px-1 text-[11px] uppercase tracking-[0.18em] text-foreground/65",
                    isSidebarCollapsed ? "sr-only" : "",
                  )}
                >
                  {group.title}
                </h3>
                <div className="space-y-1">
                  {group.items.map((item) => {
                    const isActive = pathname === item.href;
                    const isComingSoon = item.status === "coming-soon";
                    const tooltipLabel = isComingSoon
                      ? `${item.label} (Coming soon)`
                      : item.label;

                    return (
                      <Link
                        key={item.key}
                        href={item.href}
                        aria-current={isActive ? "page" : undefined}
                        title={isSidebarCollapsed ? tooltipLabel : undefined}
                        className={cn(
                          "rounded-(--radius) border transition-colors",
                          isSidebarCollapsed
                            ? "flex h-11 items-center justify-center px-2"
                            : "flex items-center justify-between px-3 py-2.5",
                          isActive
                            ? "border-accent/60 bg-accent/15 text-foreground"
                            : "border-transparent bg-transparent text-foreground/78 hover:border-border/80 hover:bg-background/80 hover:text-foreground",
                        )}
                      >
                        <span
                          className={cn(
                            "inline-flex items-center",
                            isSidebarCollapsed ? "justify-center" : "gap-2.5",
                          )}
                        >
                          <WorkspaceIcon iconKey={item.iconKey} className="h-4 w-4 shrink-0" />
                          {!isSidebarCollapsed ? (
                            <span className="text-sm font-medium">{item.label}</span>
                          ) : null}
                        </span>
                        {!isSidebarCollapsed && isComingSoon ? (
                          <span className="rounded-full border border-border bg-background/80 px-2 py-0.5 text-[10px] uppercase tracking-[0.12em] text-foreground/65">
                            Soon
                          </span>
                        ) : null}
                      </Link>
                    );
                  })}
                </div>
              </section>
            ))}
          </nav>

          <div className="mt-4 rounded-[calc(var(--radius)+6px)] border border-border/80 bg-background/70 p-4">
            <div
              className={cn(
                "flex items-center gap-3",
                isSidebarCollapsed ? "justify-center" : "",
              )}
            >
              <div
                className={cn(
                  "grid h-10 w-10 place-items-center rounded-full bg-accent/25 text-sm font-semibold text-accent",
                  isSidebarCollapsed ? "h-9 w-9 text-xs" : "",
                )}
              >
                {getInitials(session.user.full_name)}
              </div>
              <div className={cn("min-w-0", isSidebarCollapsed ? "hidden" : "")}>
                <p className="truncate text-sm font-medium text-foreground">
                  {session.user.full_name}
                </p>
                <p className="truncate text-xs text-foreground/65">{session.user.email}</p>
              </div>
            </div>

            {!isSidebarCollapsed ? (
              <p className="mt-3 text-xs text-foreground/65">
                Signed in as {session.user.role}
              </p>
            ) : null}

            <Button
              className={cn("mt-4", isSidebarCollapsed ? "h-10 w-10 p-0" : "w-full")}
              variant="outline"
              disabled={isPending}
              title="Logout"
              onClick={async () => {
                await logout();
                router.push("/login");
              }}
            >
              {isSidebarCollapsed ? (
                <LogOut className="h-4 w-4" aria-hidden />
              ) : (
                <span className="inline-flex items-center gap-2">
                  <LogOut className="h-4 w-4" aria-hidden />
                  {isPending ? "Signing out..." : "Logout"}
                </span>
              )}
            </Button>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col gap-4">
          {shouldShowDashboardHeader ? (
            <header className="rounded-[calc(var(--radius)+10px)] border border-border/80 bg-surface/90 p-4 shadow-[0_24px_60px_-32px_rgba(0,0,0,0.85)] backdrop-blur md:p-5">
              <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                <div className="space-y-1">
                  <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">
                    Welcome
                  </p>
                  <h1 className="text-2xl font-semibold text-foreground md:text-3xl">
                    {session.user.full_name}
                  </h1>
                  <p className="text-sm text-foreground/70">
                    Manage your shop, team, and website from one simple place.
                  </p>
                </div>

                <div className="grid grid-cols-1 gap-2 sm:flex sm:flex-wrap sm:justify-end">
                  <span className="rounded-full border border-border bg-background/80 px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/70">
                    Shop: {session.shop.name}
                  </span>
                  <span className="rounded-full border border-border bg-background/80 px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/70">
                    Website: {websiteAddress}
                  </span>
                </div>
              </div>

              <div className="mt-4 flex gap-2 overflow-x-auto pb-1 md:hidden">
                {mobileNavItems.map((item) => {
                  const isActive = pathname === item.href;

                  return (
                    <Link
                      key={item.key}
                      href={item.href}
                      className={cn(
                        "whitespace-nowrap rounded-full border px-3 py-1.5 text-xs font-medium uppercase tracking-[0.12em] transition-colors",
                        isActive
                          ? "border-accent/60 bg-accent/15 text-foreground"
                          : "border-border bg-background/80 text-foreground/70",
                      )}
                    >
                      <span className="inline-flex items-center gap-1.5">
                        <WorkspaceIcon iconKey={item.iconKey} className="h-3.5 w-3.5" />
                        {item.label}
                      </span>
                    </Link>
                  );
                })}
              </div>
            </header>
          ) : (
            <nav
              aria-label="Modules"
              className="rounded-[calc(var(--radius)+8px)] border border-border/80 bg-surface/85 p-2 md:hidden"
            >
              <div className="flex gap-2 overflow-x-auto pb-1">
                {mobileNavItems.map((item) => {
                  const isActive = pathname === item.href;

                  return (
                    <Link
                      key={item.key}
                      href={item.href}
                      className={cn(
                        "whitespace-nowrap rounded-full border px-3 py-1.5 text-xs font-medium uppercase tracking-[0.12em] transition-colors",
                        isActive
                          ? "border-accent/60 bg-accent/15 text-foreground"
                          : "border-border bg-background/80 text-foreground/70",
                      )}
                    >
                      <span className="inline-flex items-center gap-1.5">
                        <WorkspaceIcon iconKey={item.iconKey} className="h-3.5 w-3.5" />
                        {item.label}
                      </span>
                    </Link>
                  );
                })}
              </div>
            </nav>
          )}

          <main className="flex-1">
            {isForbidden ? <AccessDenied role={session.user.role} /> : children}
          </main>
        </div>
      </div>
    </div>
  );
}
