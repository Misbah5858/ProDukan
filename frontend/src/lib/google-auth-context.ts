export type GoogleAuthMode = "login" | "signup";

interface GoogleAuthContextBase {
  mode: GoogleAuthMode;
}

export interface GoogleLoginContext extends GoogleAuthContextBase {
  mode: "login";
  shopSlug: string;
}

export interface GoogleSignupContext extends GoogleAuthContextBase {
  mode: "signup";
}

export type GoogleAuthContext = GoogleLoginContext | GoogleSignupContext;

const GOOGLE_AUTH_CONTEXT_STORAGE_KEY = "produkan-google-auth-context";
const PENDING_GOOGLE_SIGNUP_STORAGE_KEY = "produkan-google-signup-pending";

export interface PendingGoogleSignupPayload {
  code: string;
  state: string;
}

function isObjectRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export function saveGoogleAuthContext(context: GoogleAuthContext): void {
  if (typeof window === "undefined") {
    return;
  }

  window.sessionStorage.setItem(
    GOOGLE_AUTH_CONTEXT_STORAGE_KEY,
    JSON.stringify(context),
  );
}

export function readGoogleAuthContext(): GoogleAuthContext | null {
  if (typeof window === "undefined") {
    return null;
  }

  const rawContext = window.sessionStorage.getItem(
    GOOGLE_AUTH_CONTEXT_STORAGE_KEY,
  );
  if (!rawContext) {
    return null;
  }

  try {
    const parsedContext: unknown = JSON.parse(rawContext);
    if (
      !isObjectRecord(parsedContext) ||
      typeof parsedContext.mode !== "string"
    ) {
      return null;
    }

    if (
      parsedContext.mode === "login" &&
      typeof parsedContext.shopSlug === "string" &&
      parsedContext.shopSlug.trim().length > 0
    ) {
      return {
        mode: "login",
        shopSlug: parsedContext.shopSlug,
      };
    }

    if (parsedContext.mode === "signup") {
      return {
        mode: "signup",
      };
    }

    return null;
  } catch {
    return null;
  }
}

export function clearGoogleAuthContext(): void {
  if (typeof window === "undefined") {
    return;
  }
  window.sessionStorage.removeItem(GOOGLE_AUTH_CONTEXT_STORAGE_KEY);
}

export function savePendingGoogleSignupPayload(
  payload: PendingGoogleSignupPayload,
): void {
  if (typeof window === "undefined") {
    return;
  }
  window.sessionStorage.setItem(
    PENDING_GOOGLE_SIGNUP_STORAGE_KEY,
    JSON.stringify(payload),
  );
}

export function readPendingGoogleSignupPayload(): PendingGoogleSignupPayload | null {
  if (typeof window === "undefined") {
    return null;
  }

  const rawPayload = window.sessionStorage.getItem(
    PENDING_GOOGLE_SIGNUP_STORAGE_KEY,
  );
  if (!rawPayload) {
    return null;
  }

  try {
    const parsedPayload: unknown = JSON.parse(rawPayload);
    if (!isObjectRecord(parsedPayload)) {
      return null;
    }

    if (
      typeof parsedPayload.code !== "string" ||
      typeof parsedPayload.state !== "string"
    ) {
      return null;
    }

    return {
      code: parsedPayload.code,
      state: parsedPayload.state,
    };
  } catch {
    return null;
  }
}

export function clearPendingGoogleSignupPayload(): void {
  if (typeof window === "undefined") {
    return;
  }
  window.sessionStorage.removeItem(PENDING_GOOGLE_SIGNUP_STORAGE_KEY);
}
