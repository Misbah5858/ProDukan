import { requestJson } from "@/lib/api-client";
import type { AuditEventListResponse, AuditEventQuery } from "@/types/audit";

export function listAuditEventsRequest(
  query: AuditEventQuery,
): Promise<AuditEventListResponse> {
  const params = new URLSearchParams();
  if (query.eventType) {
    params.set("event_type", query.eventType);
  }
  if (query.outcome) {
    params.set("outcome", query.outcome);
  }
  if (query.entityType) {
    params.set("entity_type", query.entityType);
  }
  params.set("limit", String(query.limit));
  params.set("offset", String(query.offset));

  return requestJson<AuditEventListResponse>(`/audit?${params.toString()}`, {
    method: "GET",
  });
}
