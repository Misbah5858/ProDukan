import type { AnchorHTMLAttributes, ReactNode } from "react";

import Link, { type LinkProps } from "next/link";

import { buttonClassName, type ButtonSize, type ButtonVariant } from "@/components/ui/button";
import { cn } from "@/lib/cn";

type AnchorProps = Omit<
  AnchorHTMLAttributes<HTMLAnchorElement>,
  keyof LinkProps | "href" | "className"
>;

interface LinkButtonProps extends LinkProps, AnchorProps {
  children: ReactNode;
  className?: string;
  variant?: ButtonVariant;
  size?: ButtonSize;
}

export function LinkButton({
  children,
  className,
  variant = "solid",
  size = "md",
  ...props
}: LinkButtonProps) {
  return (
    <Link className={cn(buttonClassName(variant, size), className)} {...props}>
      {children}
    </Link>
  );
}
