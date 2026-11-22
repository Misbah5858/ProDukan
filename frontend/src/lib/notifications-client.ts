import { requestJson } from "@/lib/api-client";
import type { NotificationListResponse } from "@/types/notifications";

export function listNotificationsRequest(
  status: string,
  limit: number,
  offset: number,
): Promise<NotificationListResponse> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  if (status) {
    params.set("status", status);
  }

  return requestJson<NotificationListResponse>(
    `/notifications?${params.toString()}`,
    { method: "GET" },
  );
}
