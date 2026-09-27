import { requestJson } from "@/lib/api-client";
import type {
  AuthResponse,
  GoogleAuthUrlResponse,
  GoogleLoginPayload,
  GoogleSignupPayload,
  LoginPayload,
  SignupCompletePayload,
  SignupStartPayload,
  SignupStartResponse,
  UserProfile,
  UserProfileUpdatePayload,
} from "@/types/auth";

export function signupStartRequest(
  payload: SignupStartPayload,
): Promise<SignupStartResponse> {
  return requestJson<SignupStartResponse>("/auth/signup/start", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function signupCompleteRequest(
  payload: SignupCompletePayload,
): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/auth/signup/complete", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginRequest(payload: LoginPayload): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchCurrentSessionRequest(): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/auth/me", {
    method: "GET",
  });
}

export function logoutRequest(): Promise<null> {
  return requestJson<null>("/auth/logout", {
    method: "POST",
  });
}

export function googleLoginUrlRequest(): Promise<GoogleAuthUrlResponse> {
  return requestJson<GoogleAuthUrlResponse>("/auth/google/login/url", {
    method: "GET",
  });
}

export function googleSignupUrlRequest(): Promise<GoogleAuthUrlResponse> {
  return requestJson<GoogleAuthUrlResponse>("/auth/google/signup/url", {
    method: "GET",
  });
}

export function googleLoginRequest(
  payload: GoogleLoginPayload,
): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/auth/google/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function googleSignupRequest(
  payload: GoogleSignupPayload,
): Promise<AuthResponse> {
  return requestJson<AuthResponse>("/auth/google/signup", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchUserProfileRequest(): Promise<UserProfile> {
  return requestJson<UserProfile>("/auth/profile", {
    method: "GET",
  });
}

export function updateUserProfileRequest(
  payload: UserProfileUpdatePayload,
): Promise<UserProfile> {
  return requestJson<UserProfile>("/auth/profile", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}
