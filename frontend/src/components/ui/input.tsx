import type { InputHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "h-10 w-full rounded-(--radius) border border-border bg-background px-3 text-sm text-foreground outline-none transition-colors placeholder:text-foreground/65 focus-visible:border-accent",
        className,
      )}
      {...props}
    />
  );
}
