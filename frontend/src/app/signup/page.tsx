"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { useAuth } from "@/auth/AuthProvider";
import { AuthFormCard } from "@/components/auth/auth-form-card";
import { GoogleContinueButton } from "@/components/auth/google-continue-button";
import { Button, Input, Label, LinkButton, PageShell } from "@/components/ui";
import { ApiClientError } from "@/lib/api-client";
import { googleSignupUrlRequest } from "@/lib/auth-client";
import { useEscapeToClose } from "@/lib/use-escape-to-close";
import {
  clearGoogleAuthContext,
  clearPendingGoogleSignupPayload,
  readPendingGoogleSignupPayload,
  saveGoogleAuthContext,
} from "@/lib/google-auth-context";

function getErrorMessage(error: unknown): string {
  if (error instanceof ApiClientError) {
    return error.message;
  }
  return "Unable to create account right now. Please try again.";
}

export default function SignupPage() {
  const router = useRouter();
  const { signupStart, googleSignup, isPending, lastUsedAuthMethod } = useAuth();

  const [ownerName, setOwnerName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [verificationNotice, setVerificationNotice] = useState<string | null>(null);
  const [isResending, setIsResending] = useState(false);
  const [resendMessage, setResendMessage] = useState<string | null>(null);
  const [resendError, setResendError] = useState<string | null>(null);
  const [isGooglePending, setIsGooglePending] = useState(false);
  const [isGoogleCompletePending, setIsGoogleCompletePending] = useState(false);
  const [isGoogleModalOpen, setIsGoogleModalOpen] = useState(false);
  const [googleShopName, setGoogleShopName] = useState("");
  const [googleModalErrorMessage, setGoogleModalErrorMessage] = useState<
    string | null
  >(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const isGoogleAuthEnabled =
    process.env.NEXT_PUBLIC_GOOGLE_AUTH_ENABLED === "true";

  useEscapeToClose(
    isGoogleModalOpen && !isGoogleCompletePending,
    handleCancelGoogleCompletion,
  );

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }

    const pendingPayload = readPendingGoogleSignupPayload();
    const searchParams = new URLSearchParams(window.location.search);
    const requestedGoogleCompletion =
      searchParams.get("google_complete") === "1";

    if (pendingPayload || requestedGoogleCompletion) {
      setIsGoogleModalOpen(true);
      if (!pendingPayload && requestedGoogleCompletion) {
        setGoogleModalErrorMessage(
          "Google signup session was not found. Please start signup with Google again.",
        );
      }
    }
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);

    if (password !== confirmPassword) {
      setErrorMessage("Passwords do not match");
      return;
    }

    try {
      const notice = await signupStart({
        owner_name: ownerName,
        email,
        password,
      });
      setVerificationNotice(notice);
      setResendMessage(null);
      setResendError(null);
    } catch (error) {
      setErrorMessage(getErrorMessage(error));
    }
  }

  async function handleResendVerification() {
    setResendMessage(null);
    setResendError(null);
    setIsResending(true);

    try {
      const notice = await signupStart({
        owner_name: ownerName,
        email,
        password,
      });
      setVerificationNotice(notice);
      setResendMessage("Verification email sent again. Check your inbox and spam folder.");
    } catch (error) {
      setResendError(getErrorMessage(error));
    } finally {
      setIsResending(false);
    }
  }

  async function handleGoogleSignup() {
    setErrorMessage(null);
    setIsGooglePending(true);

    try {
      saveGoogleAuthContext({
        mode: "signup",
      });

      const { url } = await googleSignupUrlRequest();
      window.location.assign(url);
    } catch (error) {
      setErrorMessage(getErrorMessage(error));
      setIsGooglePending(false);
    }
  }

  async function handleCompleteGoogleSignup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setGoogleModalErrorMessage(null);

    const normalizedShopName = googleShopName.trim();
    if (!normalizedShopName) {
      setGoogleModalErrorMessage("Shop name is required.");
      return;
    }

    const pendingPayload = readPendingGoogleSignupPayload();
    if (!pendingPayload) {
      setGoogleModalErrorMessage(
        "Google signup session was not found. Please start again.",
      );
      return;
    }

    setIsGoogleCompletePending(true);

    try {
      await googleSignup({
        code: pendingPayload.code,
        state: pendingPayload.state,
        shop_name: normalizedShopName,
      });
      clearPendingGoogleSignupPayload();
      clearGoogleAuthContext();
      setIsGoogleModalOpen(false);
      router.push("/dashboard");
    } catch (error) {
      setGoogleModalErrorMessage(getErrorMessage(error));
    } finally {
      setIsGoogleCompletePending(false);
    }
  }

  function handleCancelGoogleCompletion() {
    clearPendingGoogleSignupPayload();
    clearGoogleAuthContext();
    setIsGoogleModalOpen(false);
    setGoogleModalErrorMessage(null);
    if (typeof window !== "undefined") {
      window.history.replaceState({}, "", "/signup");
    }
  }

  return (
    <>
      <PageShell
        title="Create Account"
        description="Sign up with email and password first. After verification, you will add your shop name."
        actions={
          <LinkButton href="/login" variant="outline">
            Already have account
          </LinkButton>
        }
      >
        <AuthFormCard
          title="Sign Up"
          description="Start account creation. We will send a verification email."
        >
          <form className="space-y-4" onSubmit={handleSubmit}>
            <div className="space-y-2">
              <Label htmlFor="ownerName">Owner Name</Label>
              <Input
                id="ownerName"
                value={ownerName}
                onChange={(event) => {
                  setOwnerName(event.target.value);
                  setVerificationNotice(null);
                  setResendMessage(null);
                  setResendError(null);
                }}
                placeholder="Awais Khan"
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={(event) => {
                  setEmail(event.target.value);
                  setVerificationNotice(null);
                  setResendMessage(null);
                  setResendError(null);
                }}
                placeholder="owner@shop.com"
                autoComplete="email"
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="new-password"
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="confirmPassword">Confirm Password</Label>
              <Input
                id="confirmPassword"
                type="password"
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                autoComplete="new-password"
                required
              />
            </div>

            {verificationNotice ? (
              <div className="space-y-2 rounded-(--radius) border border-success/40 bg-success/10 px-3 py-2">
                <p className="text-sm text-success">{verificationNotice}</p>
                <p className="text-xs text-success">
                  The link is valid for a limited time. If it expires, restart signup or
                  resend the email below.
                </p>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => void handleResendVerification()}
                  disabled={isResending || isPending}
                >
                  {isResending ? "Resending..." : "Resend verification email"}
                </Button>
                {resendMessage ? (
                  <p className="text-xs text-success">{resendMessage}</p>
                ) : null}
                {resendError ? (
                  <p className="text-xs text-danger">{resendError}</p>
                ) : null}
              </div>
            ) : null}

            {errorMessage ? (
              <p className="rounded-(--radius) border border-danger/40 bg-danger/10 px-3 py-2 text-sm text-danger">
                {errorMessage}
              </p>
            ) : null}

            <Button type="submit" className="w-full" disabled={isPending}>
              {isPending ? "Sending Verification..." : "Continue with Email"}
            </Button>

            <div className="relative py-1 text-center text-xs uppercase tracking-wide text-foreground/75">
              <span className="bg-surface px-2">or</span>
            </div>

            <GoogleContinueButton
              label="Sign Up with Google"
              loadingLabel="Redirecting to Google..."
              isLoading={isGooglePending}
              disabled={isPending}
              lastUsed={lastUsedAuthMethod === "google"}
              onClick={handleGoogleSignup}
            />

            <p className="text-center text-sm text-foreground/70">
              Already registered?{" "}
              <LinkButton href="/login" variant="ghost" size="sm">
                Sign in
              </LinkButton>
            </p>
          </form>
        </AuthFormCard>
      </PageShell>

      {isGoogleModalOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-4">
          <div className="w-full max-w-md rounded-(--radius) border border-border bg-background p-5 shadow-2xl">
            <h2 className="text-xl font-semibold text-foreground">
              Complete Google Signup
            </h2>
            <p className="mt-2 text-sm text-foreground/70">
              Google verification is done. Add your shop name to finish account
              setup.
            </p>

            <form className="mt-4 space-y-4" onSubmit={handleCompleteGoogleSignup}>
              <div className="space-y-2">
                <Label htmlFor="googleShopName">Shop Name</Label>
                <Input
                  id="googleShopName"
                  value={googleShopName}
                  onChange={(event) => setGoogleShopName(event.target.value)}
                  placeholder="Alpha Electronics"
                  required
                />
              </div>

              {googleModalErrorMessage ? (
                <p className="rounded-(--radius) border border-danger/40 bg-danger/10 px-3 py-2 text-sm text-danger">
                  {googleModalErrorMessage}
                </p>
              ) : null}

              <div className="flex items-center justify-end gap-2">
                <Button
                  type="button"
                  variant="ghost"
                  onClick={handleCancelGoogleCompletion}
                  disabled={isGoogleCompletePending}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={isGoogleCompletePending}>
                  {isGoogleCompletePending
                    ? "Creating Shop..."
                    : "Finish Signup"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      ) : null}
    </>
  );
}
