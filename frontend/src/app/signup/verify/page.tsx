"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { useAuth } from "@/auth/AuthProvider";
import { AuthFormCard } from "@/components/auth/auth-form-card";
import { Button, Input, Label, LinkButton, PageShell } from "@/components/ui";
import { ApiClientError } from "@/lib/api-client";

function getErrorMessage(error: unknown): string {
  if (error instanceof ApiClientError) {
    return error.message;
  }
  return "Unable to complete signup right now. Please try again.";
}

export default function SignupVerifyPage() {
  const router = useRouter();
  const { signupComplete, isPending, isHydrated, isAuthenticated } = useAuth();

  const [verificationToken] = useState<string>(() => {
    if (typeof window === "undefined") {
      return "";
    }
    const searchParams = new URLSearchParams(window.location.search);
    return searchParams.get("token") ?? "";
  });
  const [shopName, setShopName] = useState("");
  const [runtimeErrorMessage, setRuntimeErrorMessage] = useState<string | null>(null);

  const errorMessage =
    runtimeErrorMessage ||
    (!verificationToken ? "Verification token is missing or invalid." : null);
  const isDeadLink =
    !verificationToken ||
    (runtimeErrorMessage !== null &&
      /(expired|used|invalid)/i.test(runtimeErrorMessage));

  useEffect(() => {
    if (isHydrated && isAuthenticated) {
      router.replace("/dashboard");
    }
  }, [isHydrated, isAuthenticated, router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setRuntimeErrorMessage(null);

    if (!verificationToken) {
      setRuntimeErrorMessage("Verification token is missing or invalid.");
      return;
    }

    try {
      await signupComplete({
        verification_token: verificationToken,
        shop_name: shopName,
      });
      router.push("/dashboard");
    } catch (error) {
      setRuntimeErrorMessage(getErrorMessage(error));
    }
  }

  return (
    <PageShell
      title="Complete Signup"
      description="Email verified. Add your shop name to finish account setup."
      actions={
        <LinkButton href="/login" variant="outline">
          Back to Login
        </LinkButton>
      }
    >
      <AuthFormCard
        title="Shop Details"
        description="This is the final step after email verification."
      >
        {isDeadLink ? (
          <div className="space-y-3">
            <p className="rounded-(--radius) border border-warning/40 bg-warning/10 px-3 py-2 text-sm text-warning">
              {errorMessage} Verification links expire and can be used only once.
            </p>
            <p className="text-sm text-foreground/70">
              Restart signup with the same email to receive a fresh verification link,
              or sign in if your account was already created.
            </p>
            <div className="flex flex-wrap gap-2">
              <LinkButton href="/signup">Restart Signup</LinkButton>
              <LinkButton href="/login" variant="outline">
                Back to Login
              </LinkButton>
            </div>
          </div>
        ) : (
          <form className="space-y-4" onSubmit={handleSubmit}>
            <div className="space-y-2">
              <Label htmlFor="shopName">Shop Name</Label>
              <Input
                id="shopName"
                value={shopName}
                onChange={(event) => setShopName(event.target.value)}
                placeholder="Alpha Electronics"
                required
              />
            </div>

            {errorMessage ? (
              <p className="rounded-(--radius) border border-danger/40 bg-danger/10 px-3 py-2 text-sm text-danger">
                {errorMessage}
              </p>
            ) : null}

            <Button type="submit" className="w-full" disabled={isPending}>
              {isPending ? "Completing Signup..." : "Create Shop and Continue"}
            </Button>
          </form>
        )}
      </AuthFormCard>
    </PageShell>
  );
}
