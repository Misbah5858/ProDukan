import type { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/cn";

export type ButtonVariant = "solid" | "outline" | "ghost";
export type ButtonSize = "sm" | "md" | "lg";

export function buttonClassName(
  variant: ButtonVariant = "solid",
  size: ButtonSize = "md",
): string {
  const baseClass =
    "inline-flex items-center justify-center rounded-(--radius) border border-transparent font-medium transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70 focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-60";

  const variantClassMap: Record<ButtonVariant, string> = {
    solid: "bg-accent text-accent-foreground hover:brightness-110",
    outline: "border-border bg-transparent text-foreground hover:bg-surface",
    ghost: "bg-transparent text-foreground hover:bg-surface",
  };

  const sizeClassMap: Record<ButtonSize, string> = {
    sm: "h-9 px-3 text-sm",
    md: "h-10 px-4 text-sm",
    lg: "h-12 px-6 text-base",
  };

  return cn(baseClass, variantClassMap[variant], sizeClassMap[size]);
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

export function Button({
  className,
  variant = "solid",
  size = "md",
  ...props
}: ButtonProps) {
  return (
    <button className={cn(buttonClassName(variant, size), className)} {...props} />
  );
}
