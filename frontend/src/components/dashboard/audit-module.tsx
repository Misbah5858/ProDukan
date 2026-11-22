"use client";

import { AlertCircle, RefreshCcw, ScrollText, ShieldCheck } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { useAuth } from "@/auth/AuthProvider";
import { AccessDenied } from "@/components/dashboard/access-denied";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Select,
  type SelectOption,
} from "@/components/ui";
import { ApiClientError } from "@/lib/api-client";
import { listAuditEventsRequest } from "@/lib/audit-client";
import type { AuditEvent } from "@/types/audit";

const PAGE_SIZE = 20;

const OUTCOME_OPTIONS: SelectOption[] = [
  { value: "", label: "All outcomes" },
  { value: "success", label: "Success" },
  { value: "conflict", label: "Conflict" },
  { value: "failed", label: "Failed" },
];

const OUTCOME_BADGE_CLASSES: Record<string, string> = {
  success: "border-success/50 bg-success/10 text-success",
  conflict: "border-warning/50 bg-warning/10 text-warning",
  failed: "border-danger/50 bg-danger/10 text-danger",
};

function formatEventTime(value: string): string {
  return new Intl.DateTimeFormat("en-PK", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function formatMetadata(metadata: Record<string, unknown>): string {
  const entries = Object.entries(metadata)
    .slice(0, 4)
    .map(([key, value]) => `${key}: ${String(value)}`);
  return entries.length > 0 ? entries.join(" · ") : "—";
}

export function AuditModule() {
  const { session } = useAuth();
  const isOwner = session?.user.role === "owner";

  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [eventTypeDraft, setEventTypeDraft] = useState("");
  const [outcomeDraft, setOutcomeDraft] = useState("");
  const [entityTypeDraft, setEntityTypeDraft] = useState("");
  const [appliedFilters, setAppliedFilters] = useState({
    eventType: "",
    outcome: "",
    entityType: "",
  });
  const [page, setPage] = useState(0);

  const loadEvents = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);

    try {
      const response = await listAuditEventsRequest({
        eventType: appliedFilters.eventType || undefined,
        outcome: appliedFilters.outcome || undefined,
        entityType: appliedFilters.entityType || undefined,
        limit: PAGE_SIZE,
        offset: page * PAGE_SIZE,
      });
      setEvents(response.items);
      setTotal(response.total);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load the audit log right now.";
      setLoadError(message);
    } finally {
      setIsLoading(false);
    }
  }, [appliedFilters, page]);

  useEffect(() => {
    if (!isOwner) {
      return;
    }
    void loadEvents();
  }, [isOwner, loadEvents]);

  if (!isOwner) {
    return <AccessDenied role={session?.user.role ?? "unknown"} />;
  }

  function handleApplyFilters(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(0);
    setAppliedFilters({
      eventType: eventTypeDraft.trim(),
      outcome: outcomeDraft,
      entityType: entityTypeDraft.trim(),
    });
  }

  function handleResetFilters() {
    setEventTypeDraft("");
    setOutcomeDraft("");
    setEntityTypeDraft("");
    setPage(0);
    setAppliedFilters({ eventType: "", outcome: "", entityType: "" });
  }

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <section className="space-y-4">
      <h1 className="sr-only">Audit Log</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Compliance</p>
          <CardTitle className="flex items-center gap-2">
            <ScrollText className="h-5 w-5 text-accent" aria-hidden />
            Audit Log
          </CardTitle>
          <CardDescription>
            Append-only record of sensitive actions in this shop. Newest first. Only the
            shop owner can read it.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-3" onSubmit={handleApplyFilters}>
            <div className="grid gap-3 sm:grid-cols-4">
              <div className="space-y-1.5">
                <Label htmlFor="audit-event-type">Event Type</Label>
                <Input
                  id="audit-event-type"
                  value={eventTypeDraft}
                  onChange={(event) => setEventTypeDraft(event.target.value)}
                  placeholder="inventory.stock_adjust"
                  maxLength={80}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="audit-outcome">Outcome</Label>
                <Select
                  id="audit-outcome"
                  value={outcomeDraft}
                  options={OUTCOME_OPTIONS}
                  onValueChange={(value) => setOutcomeDraft(value)}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="audit-entity-type">Entity Type</Label>
                <Input
                  id="audit-entity-type"
                  value={entityTypeDraft}
                  onChange={(event) => setEntityTypeDraft(event.target.value)}
                  placeholder="inventory_item"
                  maxLength={40}
                />
              </div>
              <div className="flex items-end gap-2">
                <Button type="submit" disabled={isLoading}>
                  Apply Filters
                </Button>
                <Button type="button" variant="outline" onClick={handleResetFilters}>
                  Reset
                </Button>
              </div>
            </div>
          </form>

          <p className="mt-3 inline-flex items-center gap-1 text-xs text-foreground/65">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden />
            {total} event(s) match the current filters.
          </p>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Events</CardTitle>
          <CardDescription>
            Page {page + 1} of {totalPages}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {loadError ? (
            <p className="inline-flex items-center gap-1 text-sm text-danger">
              <AlertCircle className="h-4 w-4" aria-hidden />
              {loadError}
            </p>
          ) : null}

          {isLoading ? (
            <p className="inline-flex items-center gap-1 text-sm text-foreground/65">
              <RefreshCcw className="h-4 w-4 animate-spin" aria-hidden />
              Loading audit events...
            </p>
          ) : null}

          {!isLoading && !loadError && events.length === 0 ? (
            <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
              No audit events match these filters. Reset the filters or perform a tracked action.
            </p>
          ) : null}

          {events.length > 0 ? (
            <>
              <div
                className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60"
                role="region"
                aria-label="Audit events table"
                tabIndex={0}
              >
                <table className="min-w-full text-sm">
                  <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                    <tr>
                      <th className="px-3 py-2">Time</th>
                      <th className="px-3 py-2">Event</th>
                      <th className="px-3 py-2">Outcome</th>
                      <th className="px-3 py-2">Actor</th>
                      <th className="px-3 py-2">Entity</th>
                      <th className="px-3 py-2">Metadata</th>
                    </tr>
                  </thead>
                  <tbody>
                    {events.map((auditEvent) => {
                      const outcomeClass =
                        OUTCOME_BADGE_CLASSES[auditEvent.outcome] ??
                        "border-border bg-background text-foreground/75";
                      return (
                        <tr key={auditEvent.id} className="border-b border-border/60 text-foreground/85">
                          <td className="whitespace-nowrap px-3 py-2">
                            {formatEventTime(auditEvent.created_at)}
                          </td>
                          <td className="px-3 py-2">{auditEvent.event_type}</td>
                          <td className="px-3 py-2">
                            <span className={`rounded-full border px-2 py-1 text-xs ${outcomeClass}`}>
                              {auditEvent.outcome}
                            </span>
                          </td>
                          <td className="px-3 py-2">
                            {auditEvent.actor_user_id
                              ? `User ${auditEvent.actor_user_id.slice(0, 8)}`
                              : "System"}
                          </td>
                          <td className="px-3 py-2">
                            {auditEvent.entity_type
                              ? `${auditEvent.entity_type}${
                                  auditEvent.entity_id
                                    ? ` · ${auditEvent.entity_id.slice(0, 8)}`
                                    : ""
                                }`
                              : "—"}
                          </td>
                          <td
                            className="max-w-72 truncate px-3 py-2 text-xs text-foreground/65"
                            title={JSON.stringify(auditEvent.metadata)}
                          >
                            {formatMetadata(auditEvent.metadata)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 rounded-(--radius) border border-border/70 bg-background/50 px-3 py-2">
                <p className="text-xs text-foreground/65">
                  {total} event(s) · page size {PAGE_SIZE}
                </p>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={page <= 0 || isLoading}
                    onClick={() => setPage((currentPage) => Math.max(0, currentPage - 1))}
                  >
                    Previous
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={page + 1 >= totalPages || isLoading}
                    onClick={() => setPage((currentPage) => currentPage + 1)}
                  >
                    Next
                  </Button>
                </div>
              </div>
            </>
          ) : null}
        </CardContent>
      </Card>
    </section>
  );
}
