"use client";

import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { ApiClientError } from "@/lib/api-client";
import {
  fetchCurrentSessionRequest,
  googleLoginRequest,
  googleSignupRequest,
  loginRequest,
  logoutRequest,
  signupCompleteRequest,
  signupStartRequest,
} from "@/lib/auth-client";
import type {
  AuthMethod,
  AuthResponse,
  AuthSession,
  GoogleLoginPayload,
  GoogleSignupPayload,
  LoginPayload,
  SignupCompletePayload,
  SignupStartPayload,
} from "@/types/auth";

interface AuthContextValue {
  session: AuthSession | null;
  isPending: boolean;
  isHydrated: boolean;
  isAuthenticated: boolean;
  lastUsedAuthMethod: AuthMethod | null;
  signupStart: (payload: SignupStartPayload) => Promise<string>;
  signupComplete: (payload: SignupCompletePayload) => Promise<void>;
  login: (payload: LoginPayload) => Promise<void>;
  googleLogin: (payload: GoogleLoginPayload) => Promise<void>;
  googleSignup: (payload: GoogleSignupPayload) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);
const LAST_USED_AUTH_METHOD_KEY = "produkan-last-auth-method";

function isAuthMethod(value: unknown): value is AuthMethod {
  return value === "password" || value === "google";
}

function shouldBootstrapSession(): boolean {
  if (typeof window === "undefined") {
    return true;
  }

  const currentPath = window.location.pathname.toLowerCase();
  if (currentPath.startsWith("/shop/")) {
    return false;
  }

  const hostname = window.location.hostname.toLowerCase();
  if (hostname.endsWith(".localhost") && hostname !== "localhost") {
    return false;
  }

  const storeRootDomain = (
    process.env.NEXT_PUBLIC_STORE_ROOT_DOMAIN ?? "local"
  )
    .trim()
    .toLowerCase();

  if (
    storeRootDomain &&
    hostname !== storeRootDomain &&
    hostname.endsWith(`.${storeRootDomain}`)
  ) {
    return false;
  }

  return true;
}

function toSession(authResponse: AuthResponse): AuthSession {
  return {
    shop: authResponse.shop,
    user: authResponse.user,
    authMethod: authResponse.auth_method,
  };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [isPending, setIsPending] = useState(false);
  const [isHydrated, setIsHydrated] = useState(false);
  const [lastUsedAuthMethod, setLastUsedAuthMethod] =
    useState<AuthMethod | null>(null);

  function recordLastUsedAuthMethod(method: AuthMethod) {
    setLastUsedAuthMethod(method);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(LAST_USED_AUTH_METHOD_KEY, method);
    }
  }

  useEffect(() => {
    let isMounted = true;

    if (typeof window !== "undefined") {
      const storedMethod = window.localStorage.getItem(LAST_USED_AUTH_METHOD_KEY);
      if (isAuthMethod(storedMethod)) {
        setLastUsedAuthMethod(storedMethod);
      }
    }

    async function bootstrapSession() {
      if (!shouldBootstrapSession()) {
        if (isMounted) {
          setIsPending(false);
          setIsHydrated(true);
        }
        return;
      }

      setIsPending(true);
      try {
        const currentSession = await fetchCurrentSessionRequest();
        if (isMounted) {
          setSession(toSession(currentSession));
          setLastUsedAuthMethod(currentSession.auth_method);
          if (typeof window !== "undefined") {
            window.localStorage.setItem(
              LAST_USED_AUTH_METHOD_KEY,
              currentSession.auth_method,
            );
          }
        }
      } catch (error) {
        if (
          isMounted &&
          error instanceof ApiClientError &&
          error.status === 401
        ) {
          setSession(null);
        }
      } finally {
        if (isMounted) {
          setIsPending(false);
          setIsHydrated(true);
        }
      }
    }

    void bootstrapSession();

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    function handleSessionExpired() {
      setSession(null);
    }

    window.addEventListener("produkan:session-expired", handleSessionExpired);
    return () => {
      window.removeEventListener("produkan:session-expired", handleSessionExpired);
    };
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      isPending,
      isHydrated,
      isAuthenticated: Boolean(session),
      lastUsedAuthMethod,
      signupStart: async (payload: SignupStartPayload) => {
        setIsPending(true);
        try {
          const response = await signupStartRequest(payload);
          return response.message;
        } finally {
          setIsPending(false);
        }
      },
      signupComplete: async (payload: SignupCompletePayload) => {
        setIsPending(true);
        try {
          const authResponse = await signupCompleteRequest(payload);
          setSession(toSession(authResponse));
          recordLastUsedAuthMethod(authResponse.auth_method);
        } finally {
          setIsPending(false);
        }
      },
      login: async (payload: LoginPayload) => {
        setIsPending(true);
        try {
          const authResponse = await loginRequest(payload);
          setSession(toSession(authResponse));
          recordLastUsedAuthMethod(authResponse.auth_method);
        } finally {
          setIsPending(false);
        }
      },
      googleLogin: async (payload: GoogleLoginPayload) => {
        setIsPending(true);
        try {
          const authResponse = await googleLoginRequest(payload);
          setSession(toSession(authResponse));
          recordLastUsedAuthMethod(authResponse.auth_method);
        } finally {
          setIsPending(false);
        }
      },
      googleSignup: async (payload: GoogleSignupPayload) => {
        setIsPending(true);
        try {
          const authResponse = await googleSignupRequest(payload);
          setSession(toSession(authResponse));
          recordLastUsedAuthMethod(authResponse.auth_method);
        } finally {
          setIsPending(false);
        }
      },
      logout: async () => {
        setIsPending(true);
        try {
          await logoutRequest();
        } finally {
          setSession(null);
          setIsPending(false);
        }
      },
    }),
    [session, isPending, isHydrated, lastUsedAuthMethod],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }

  return context;
}
