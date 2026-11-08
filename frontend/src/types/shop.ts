export type ShopRole = "owner" | "manager" | "staff";
export type ShopMemberRole = "manager" | "staff";

export interface ShopProfile {
  id: string;
  name: string;
  slug: string;
  address: string | null;
  contact_email: string | null;
  contact_phone: string | null;
}

export interface ShopProfileUpdatePayload {
  name: string;
  address?: string | null;
  contact_email?: string | null;
  contact_phone?: string | null;
}

export interface ShopMember {
  id: string;
  full_name: string;
  email: string;
  role: ShopRole;
  is_active: boolean;
  created_at: string;
}

export interface ShopMemberListResponse {
  items: ShopMember[];
}

export interface ShopMemberCreatePayload {
  full_name: string;
  email: string;
  password: string;
  role: ShopMemberRole;
}

export interface ShopMemberDeleteResponse {
  removed_member_id: string;
}
