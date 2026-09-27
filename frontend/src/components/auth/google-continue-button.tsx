import { Button } from "@/components/ui";
import { cn } from "@/lib/cn";

interface GoogleContinueButtonProps {
  label: string;
  loadingLabel: string;
  isLoading: boolean;
  disabled?: boolean;
  lastUsed?: boolean;
  onClick: () => void;
  className?: string;
}

function GoogleMark() {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 18 18"
      aria-hidden="true"
      focusable="false"
    >
      <path
        fill="#EA4335"
        d="M9 7.2v3.6h5.09c-.22 1.16-.88 2.14-1.87 2.79l3.03 2.36c1.77-1.63 2.79-4.03 2.79-6.88 0-.66-.06-1.29-.17-1.9H9z"
      />
      <path
        fill="#34A853"
        d="M9 18c2.43 0 4.47-.81 5.96-2.2l-3.03-2.36c-.84.56-1.92.9-2.93.9-2.25 0-4.15-1.52-4.83-3.56H1.03v2.43A9 9 0 0 0 9 18z"
      />
      <path
        fill="#4A90E2"
        d="M4.17 10.78A5.4 5.4 0 0 1 3.9 9c0-.62.1-1.22.27-1.78V4.79H1.03A9 9 0 0 0 0 9c0 1.45.35 2.82 1.03 4.21l3.14-2.43z"
      />
      <path
        fill="#FBBC05"
        d="M9 3.58c1.32 0 2.5.45 3.43 1.33l2.57-2.57C13.46.92 11.43 0 9 0 5.48 0 2.43 2.01 1.03 4.79l3.14 2.43C4.85 5.1 6.75 3.58 9 3.58z"
      />
    </svg>
  );
}

export function GoogleContinueButton({
  label,
  loadingLabel,
  isLoading,
  disabled,
  lastUsed,
  onClick,
  className,
}: GoogleContinueButtonProps) {
  return (
    <Button
      type="button"
      variant="outline"
      className={cn(
        "w-full justify-between border-border/80 bg-background px-3 text-foreground shadow-[0_8px_24px_-16px_rgba(15,23,42,0.45)] hover:border-accent/40 hover:bg-surface cursor-pointer",
        className,
      )}
      onClick={onClick}
      disabled={disabled || isLoading}
    >
      <span className="inline-flex items-center gap-3">
        <span className="grid h-7 w-7 place-items-center rounded-full border border-border/70 bg-white">
          <GoogleMark />
        </span>
        <span>{isLoading ? loadingLabel : label}</span>
      </span>
      {lastUsed ? (
        <span className="rounded-full border border-border bg-surface px-2 py-0.5 text-[10px] uppercase tracking-wide text-foreground/70">
          Last used
        </span>
      ) : (
        <></>
      )}
    </Button>
  );
}
