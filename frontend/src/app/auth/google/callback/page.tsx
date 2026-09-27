"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";

import { useAuth } from "@/auth/AuthProvider";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  LinkButton,
  PageShell,
} from "@/components/ui";
import { ApiClientError } from "@/lib/api-client";
import {
  clearGoogleAuthContext,
  readGoogleAuthContext,
  savePendingGoogleSignupPayload,
} from "@/lib/google-auth-context";

function getErrorMessage(error: unknown): string {
  if (error instanceof ApiClientError) {
    return error.message;
  }
  return "Unable to complete Google authentication right now.";
}

function GoogleAuthFallback() {
  return (
    <PageShell
      title="Google Authentication"
      description="Completing your secure sign-in..."
    >
      <Card className="mx-auto w-full max-w-md">
        <CardHeader>
          <CardTitle>Finalizing Login</CardTitle>
          <CardDescription>
            Please wait while we verify your Google account.
          </CardDescription>
        </CardHeader>
      </Card>
    </PageShell>
  );
}

function GoogleAuthCallbackContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const hasStarted = useRef(false);

  const { googleLogin, isHydrated, isAuthenticated } = useAuth();

  const [runtimeErrorMessage, setRuntimeErrorMessage] = useState<string | null>(
    null,
  );

  const providerError = searchParams.get("error");
  const callbackCode = searchParams.get("code");
  const callbackState = searchParams.get("state");

  const callbackErrorMessage = providerError
    ? "Google sign-in was cancelled or denied."
    : !callbackCode || !callbackState
      ? "Google callback is missing required parameters."
      : null;

  const errorMessage = runtimeErrorMessage ?? callbackErrorMessage;

  useEffect(() => {
    if (!isHydrated || hasStarted.current) {
      return;
    }

    if (isAuthenticated) {
      router.replace("/dashboard");
      return;
    }

    if (callbackErrorMessage) {
      clearGoogleAuthContext();
      return;
    }

    if (!callbackCode || !callbackState) {
      return;
    }

    const oauthCode = callbackCode;
    const oauthState = callbackState;

    const context = readGoogleAuthContext();
    if (!context) {
      Promise.resolve().then(() => {
        setRuntimeErrorMessage(
          "Google auth context was not found. Please start the flow again.",
        );
      });
      return;
    }

    const authContext = context;

    hasStarted.current = true;

    async function completeGoogleAuth() {
      try {
        if (authContext.mode === "login") {
          await googleLogin({
            code: oauthCode,
            state: oauthState,
            shop_slug: authContext.shopSlug,
          });
          clearGoogleAuthContext();
          router.replace("/dashboard");
        } else {
          savePendingGoogleSignupPayload({
            code: oauthCode,
            state: oauthState,
          });
          clearGoogleAuthContext();
          router.replace("/signup?google_complete=1");
        }
      } catch (error) {
        clearGoogleAuthContext();
        setRuntimeErrorMessage(getErrorMessage(error));
      }
    }

    void completeGoogleAuth();
  }, [
    callbackCode,
    callbackErrorMessage,
    callbackState,
    googleLogin,
    isAuthenticated,
    isHydrated,
    router,
  ]);

  if (!errorMessage) {
    return <GoogleAuthFallback />;
  }

  return (
    <PageShell
      title="Google Authentication"
      description="We could not complete Google sign-in."
    >
      <Card className="mx-auto w-full max-w-md">
        <CardHeader>
          <CardTitle>Authentication Failed</CardTitle>
          <CardDescription>{errorMessage}</CardDescription>
        </CardHeader>
        <CardContent className="flex gap-3">
          <LinkButton href="/login">Go to Login</LinkButton>
          <LinkButton href="/signup" variant="outline">
            Go to Signup
          </LinkButton>
        </CardContent>
      </Card>
    </PageShell>
  );
}

export default function GoogleAuthCallbackPage() {
  return (
    <Suspense fallback={<GoogleAuthFallback />}>
      <GoogleAuthCallbackContent />
    </Suspense>
  );
}
