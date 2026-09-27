export type UserRole = "owner" | "manager" | "staff";
export type AuthMethod = "password" | "google";

export interface ShopSummary {
  id: string;
  name: string;
  slug: string;
}

export interface AuthUser {
  id: string;
  shop_id: string;
  full_name: string;
  email: string;
  role: UserRole;
}

export interface AuthResponse {
  shop: ShopSummary;
  user: AuthUser;
  auth_method: AuthMethod;
}

export interface SignupStartPayload {
  owner_name: string;
  email: string;
  password: string;
}

export interface SignupStartResponse {
  message: string;
}

export interface SignupCompletePayload {
  verification_token: string;
  shop_name: string;
}

export interface LoginPayload {
  shop_slug: string;
  email: string;
  password: string;
}

export interface GoogleAuthUrlResponse {
  url: string;
}

export interface GoogleLoginPayload {
  code: string;
  state: string;
  shop_slug: string;
}

export interface GoogleSignupPayload {
  code: string;
  state: string;
  shop_name: string;
}

export interface AuthSession {
  shop: ShopSummary;
  user: AuthUser;
  authMethod: AuthMethod;
}

export interface UserProfile {
  id: string;
  shop_id: string;
  full_name: string;
  email: string;
  role: UserRole;
  phone: string | null;
  bio: string | null;
  is_active: boolean;
  email_verified: boolean;
}

export interface UserProfileUpdatePayload {
  full_name: string;
  phone?: string | null;
  bio?: string | null;
}
