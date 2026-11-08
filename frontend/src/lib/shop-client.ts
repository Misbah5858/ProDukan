import { requestJson } from "@/lib/api-client";
import type {
  ShopMember,
  ShopMemberCreatePayload,
  ShopMemberDeleteResponse,
  ShopMemberListResponse,
  ShopProfile,
  ShopProfileUpdatePayload,
} from "@/types/shop";

export function fetchShopProfileRequest(): Promise<ShopProfile> {
  return requestJson<ShopProfile>("/shops/profile", {
    method: "GET",
  });
}

export function updateShopProfileRequest(
  payload: ShopProfileUpdatePayload,
): Promise<ShopProfile> {
  return requestJson<ShopProfile>("/shops/profile", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function listShopMembersRequest(): Promise<ShopMemberListResponse> {
  return requestJson<ShopMemberListResponse>("/shops/members", {
    method: "GET",
  });
}

export function createShopMemberRequest(
  payload: ShopMemberCreatePayload,
): Promise<ShopMember> {
  return requestJson<ShopMember>(
    "/shops/members",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function revokeShopMemberRequest(
  memberId: string,
): Promise<ShopMemberDeleteResponse> {
  return requestJson<ShopMemberDeleteResponse>(
    `/shops/members/${encodeURIComponent(memberId)}`,
    {
      method: "DELETE",
    },
  );
}
