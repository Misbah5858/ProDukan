import { ShieldAlert } from "lucide-react";
import Link from "next/link";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui";

interface AccessDeniedProps {
  role: string;
}

export function AccessDenied({ role }: AccessDeniedProps) {
  return (
    <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
      <CardHeader>
        <div className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-danger/15 text-danger">
          <ShieldAlert className="h-5 w-5" aria-hidden />
        </div>
        <p className="mt-2 text-xs uppercase tracking-[0.16em] text-foreground/65">
          403 — Forbidden
        </p>
        <CardTitle>Access Denied</CardTitle>
        <CardDescription>
          Your role ({role}) does not have permission to open this area. Ask the shop
          owner if you need access.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-wrap gap-2">
        <Link
          href="/dashboard"
          className="inline-flex h-10 items-center justify-center rounded-(--radius) bg-accent px-4 text-sm font-medium text-accent-foreground"
        >
          Return to Overview
        </Link>
        <Link
          href="/dashboard/sales"
          className="inline-flex h-10 items-center justify-center rounded-(--radius) border border-border bg-background/80 px-4 text-sm font-medium text-foreground"
        >
          Go to Orders
        </Link>
      </CardContent>
    </Card>
  );
}
