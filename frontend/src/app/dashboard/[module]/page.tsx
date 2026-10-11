"use client";

import Link from "next/link";
import { useParams } from "next/navigation";

import { InventoryModule } from "@/components/dashboard/inventory-module";
import { PayrollModule } from "@/components/dashboard/payroll-module";
import { ReportsModule } from "@/components/dashboard/reports-module";
import { SalesModule } from "@/components/dashboard/sales-module";
import { WebsiteModule } from "@/components/dashboard/website-module";
import { getWorkspaceModuleBySlug } from "@/components/dashboard/workspace-nav";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui";

function toTitleCase(value: string): string {
  return value
    .split("-")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export default function DashboardModulePage() {
  const params = useParams<{ module: string }>();
  const moduleSlug = params.module;
  const moduleConfig = getWorkspaceModuleBySlug(moduleSlug);

  if (!moduleConfig) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
        <CardHeader>
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Module</p>
          <CardTitle>{toTitleCase(moduleSlug)} Not Found</CardTitle>
          <CardDescription>
            This module route does not exist in the workspace map.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Link
            href="/dashboard"
            className="inline-flex h-10 items-center justify-center rounded-(--radius) border border-border bg-background/80 px-4 text-sm font-medium text-foreground"
          >
            Return to Overview
          </Link>
        </CardContent>
      </Card>
    );
  }

  if (moduleConfig.moduleSlug === "inventory") {
    return <InventoryModule />;
  }

  if (moduleConfig.moduleSlug === "sales") {
    return <SalesModule />;
  }

  if (moduleConfig.moduleSlug === "payroll") {
    return <PayrollModule />;
  }

  if (moduleConfig.moduleSlug === "reports") {
    return <ReportsModule />;
  }

  if (moduleConfig.moduleSlug === "website") {
    return <WebsiteModule />;
  }

  return (
    <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
      <CardHeader>
        <CardTitle>{moduleConfig.label} Unavailable</CardTitle>
        <CardDescription>
          This workspace area does not have a screen yet. Use the navigation to open an
          available module.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Link
          href="/dashboard"
          className="inline-flex h-10 items-center justify-center rounded-(--radius) border border-border bg-background/80 px-4 text-sm font-medium text-foreground"
        >
          Return to Overview
        </Link>
      </CardContent>
    </Card>
  );
}
