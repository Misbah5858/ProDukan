"use client";

import { AlertCircle, Bell, RefreshCcw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { useAuth } from "@/auth/AuthProvider";
import { AccessDenied } from "@/components/dashboard/access-denied";
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Select,
  type SelectOption,
} from "@/components/ui";
import { canManage } from "@/lib/access";
import { ApiClientError } from "@/lib/api-client";
import { listNotificationsRequest } from "@/lib/notifications-client";
import type { AppNotification } from "@/types/notifications";

const PAGE_SIZE = 20;

const STATUS_OPTIONS: SelectOption[] = [
  { value: "", label: "All statuses" },
  { value: "sent", label: "Sent" },
  { value: "pending", label: "Pending" },
  { value: "failed", label: "Failed" },
];

const STATUS_BADGE_CLASSES: Record<string, string> = {
  sent: "border-success/50 bg-success/10 text-success",
  pending: "border-warning/50 bg-warning/10 text-warning",
  failed: "border-danger/50 bg-danger/10 text-danger",
};

function formatNotificationTime(value: string): string {
  return new Intl.DateTimeFormat("en-PK", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function NotificationsModule() {
  const { session } = useAuth();
  const canView = canManage(session?.user.role);

  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const loadNotifications = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);

    try {
      const response = await listNotificationsRequest(
        statusFilter,
        PAGE_SIZE,
        page * PAGE_SIZE,
      );
      setNotifications(response.items);
      setTotal(response.total);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load notifications right now.";
      setLoadError(message);
    } finally {
      setIsLoading(false);
    }
  }, [page, statusFilter]);

  useEffect(() => {
    if (!canView) {
      return;
    }
    void loadNotifications();
  }, [canView, loadNotifications]);

  if (!canView) {
    return <AccessDenied role={session?.user.role ?? "unknown"} />;
  }

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <section className="space-y-4">
      <h1 className="sr-only">Notification Center</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Compliance</p>
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-5 w-5 text-accent" aria-hidden />
            Notification Center
          </CardTitle>
          <CardDescription>
            Email delivery history for this shop. Failed sends keep their last error so the
            owner can act on them.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap items-end justify-between gap-3">
          <div className="min-w-52 space-y-1.5">
            <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">Status</p>
            <Select
              value={statusFilter}
              options={STATUS_OPTIONS}
              onValueChange={(value) => {
                setStatusFilter(value);
                setPage(0);
              }}
            />
          </div>
          <div className="flex items-center gap-2">
            <p className="text-xs text-foreground/65">{total} notification(s)</p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => void loadNotifications()}
              disabled={isLoading}
            >
              <RefreshCcw className="mr-2 h-3.5 w-3.5" aria-hidden />
              {isLoading ? "Refreshing..." : "Refresh"}
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Delivery History</CardTitle>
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
              Loading notifications...
            </p>
          ) : null}

          {!isLoading && !loadError && notifications.length === 0 ? (
            <p className="rounded-(--radius) border border-dashed border-border bg-background/50 p-3 text-sm text-foreground/70">
              No notifications match this status. Perform a key action such as a low-stock
              adjustment or a cancelled order.
            </p>
          ) : null}

          {notifications.length > 0 ? (
            <>
              <div
                className="overflow-x-auto rounded-(--radius) border border-border/80 bg-background/60"
                role="region"
                aria-label="Notification delivery table"
                tabIndex={0}
              >
                <table className="min-w-full text-sm">
                  <thead className="border-b border-border/80 bg-background/80 text-left text-xs uppercase tracking-[0.12em] text-foreground/65">
                    <tr>
                      <th className="px-3 py-2">Time</th>
                      <th className="px-3 py-2">Event</th>
                      <th className="px-3 py-2">Subject</th>
                      <th className="px-3 py-2">Recipient</th>
                      <th className="px-3 py-2">Status</th>
                      <th className="px-3 py-2">Attempts</th>
                      <th className="px-3 py-2">Last Error</th>
                    </tr>
                  </thead>
                  <tbody>
                    {notifications.map((notification) => {
                      const statusClass =
                        STATUS_BADGE_CLASSES[notification.status] ??
                        "border-border bg-background text-foreground/75";
                      return (
                        <tr
                          key={notification.id}
                          className="border-b border-border/60 text-foreground/85"
                        >
                          <td className="whitespace-nowrap px-3 py-2">
                            {formatNotificationTime(notification.created_at)}
                          </td>
                          <td className="px-3 py-2">{notification.event_type}</td>
                          <td
                            className="max-w-64 truncate px-3 py-2"
                            title={notification.subject}
                          >
                            {notification.subject}
                          </td>
                          <td className="px-3 py-2">{notification.recipient_email}</td>
                          <td className="px-3 py-2">
                            <span className={`rounded-full border px-2 py-1 text-xs ${statusClass}`}>
                              {notification.status}
                            </span>
                          </td>
                          <td className="px-3 py-2">{notification.attempts}</td>
                          <td
                            className="max-w-56 truncate px-3 py-2 text-xs text-danger"
                            title={notification.last_error ?? ""}
                          >
                            {notification.last_error ?? "—"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 rounded-(--radius) border border-border/70 bg-background/50 px-3 py-2">
                <p className="text-xs text-foreground/65">
                  {total} notification(s) · page size {PAGE_SIZE}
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
