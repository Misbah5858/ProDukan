export type AuditOutcome = "success" | "conflict" | "failed";

export interface AuditEvent {
  id: string;
  shop_id: string | null;
  actor_user_id: string | null;
  event_type: string;
  outcome: AuditOutcome | string;
  entity_type: string | null;
  entity_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface AuditEventListResponse {
  items: AuditEvent[];
  total: number;
}

export interface AuditEventQuery {
  eventType?: string;
  outcome?: string;
  entityType?: string;
  limit: number;
  offset: number;
}
