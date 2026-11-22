export type NotificationStatus = "pending" | "sent" | "failed";

export interface AppNotification {
  id: string;
  event_type: string;
  channel: string;
  recipient_email: string;
  subject: string;
  body: string;
  status: NotificationStatus | string;
  provider_id: string | null;
  attempts: number;
  last_error: string | null;
  entity_type: string | null;
  entity_id: string | null;
  created_at: string;
  sent_at: string | null;
}

export interface NotificationListResponse {
  items: AppNotification[];
  total: number;
}
