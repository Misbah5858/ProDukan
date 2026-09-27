"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { useAuth } from "@/auth/AuthProvider";
import { AuthFormCard } from "@/components/auth/auth-form-card";
import { GoogleContinueButton } from "@/components/auth/google-continue-button";
import { Button, Input, Label, LinkButton, PageShell } from "@/components/ui";
import { ApiClientError } from "@/lib/api-client";
import { googleLoginUrlRequest } from "@/lib/auth-client";
import { saveGoogleAuthContext } from "@/lib/google-auth-context";

function getNextPath(): string {
  if (typeof window === "undefined") {
    return "/dashboard";
  }
  const nextPath = new URLSearchParams(window.location.search).get("next");
  return nextPath && nextPath.startsWith("/") ? nextPath : "/dashboard";
}

function getErrorMessage(error: unknown): string {
  if (error instanceof ApiClientError) {
    return error.message;
  }
  return "Unable to sign in right now. Please try again.";
}

export default function LoginPage() {
  const router = useRouter();
  const { login, isPending, isHydrated, isAuthenticated, lastUsedAuthMethod } =
    useAuth();

  const [shopSlug, setShopSlug] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isGooglePending, setIsGooglePending] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const isGoogleAuthEnabled =
    process.env.NEXT_PUBLIC_GOOGLE_AUTH_ENABLED === "true";

  useEffect(() => {
    if (isHydrated && isAuthenticated) {
      router.push(getNextPath());
    }
  }, [isHydrated, isAuthenticated, router]);

  if (isHydrated && isAuthenticated) {
    return null;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);

    try {
      await login({
        shop_slug: shopSlug,
        email,
        password,
      });
      router.push(getNextPath());
    } catch (error) {
      setErrorMessage(getErrorMessage(error));
    }
  }

  async function handleGoogleLogin() {
    const normalizedSlug = shopSlug.trim().toLowerCase();
    if (!normalizedSlug) {
      setErrorMessage("Shop slug is required for Google login.");
      return;
    }

    setErrorMessage(null);
    setIsGooglePending(true);

    try {
      saveGoogleAuthContext({
        mode: "login",
        shopSlug: normalizedSlug,
      });

      const { url } = await googleLoginUrlRequest();
      window.location.assign(url);
    } catch (error) {
      setErrorMessage(getErrorMessage(error));
      setIsGooglePending(false);
    }
  }

  return (
    <PageShell
      title="Login"
      description="Access your ProDukan workspace securely."
      actions={
        <LinkButton href="/signup" variant="outline">
          Create Account
        </LinkButton>
      }
    >
      <AuthFormCard
        title="Sign In"
        description="Use your shop slug, email, and password."
      >
        <form className="space-y-4" onSubmit={handleSubmit}>
          <div className="space-y-2">
            <Label htmlFor="shopSlug">Shop Slug</Label>
            <Input
              id="shopSlug"
              value={shopSlug}
              onChange={(event) => setShopSlug(event.target.value)}
              placeholder="alpha-shop"
              autoComplete="organization"
              required
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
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
              autoComplete="current-password"
              required
            />
          </div>

          {errorMessage ? (
            <p className="rounded-(--radius) border border-danger/40 bg-danger/10 px-3 py-2 text-sm text-danger">
              {errorMessage}
            </p>
          ) : null}

          <Button type="submit" className="w-full" disabled={isPending}>
            {isPending ? "Signing In..." : "Sign In"}
          </Button>

          {isGoogleAuthEnabled ? (
            <>
              <div className="relative py-1 text-center text-xs uppercase tracking-wide text-foreground/75">
                <span className="bg-surface px-2">or</span>
              </div>

              <GoogleContinueButton
            label="Continue with Google"
            loadingLabel="Redirecting to Google..."
            isLoading={isGooglePending}
            disabled={isPending}
            lastUsed={lastUsedAuthMethod === "google"}
                onClick={handleGoogleLogin}
              />
            </>
          ) : null}

          <p className="text-center text-sm text-foreground/70">
            New to ProDukan?{" "}
            <LinkButton href="/signup" variant="ghost" size="sm">
              Create account
            </LinkButton>
          </p>
        </form>
      </AuthFormCard>
    </PageShell>
  );
}
