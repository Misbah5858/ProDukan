"use client";

import { Check, ChevronDown } from "lucide-react";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";

import { cn } from "@/lib/cn";

export interface SelectOption {
  value: string;
  label: string;
  description?: string;
  disabled?: boolean;
}

interface SelectProps {
  id?: string;
  name?: string;
  value: string;
  options: SelectOption[];
  placeholder?: string;
  disabled?: boolean;
  className?: string;
  ariaLabel?: string;
  onValueChange: (value: string) => void;
}

export function Select({
  id,
  name,
  value,
  options,
  placeholder = "Select an option",
  disabled = false,
  className,
  ariaLabel,
  onValueChange,
}: SelectProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const buttonRef = useRef<HTMLButtonElement | null>(null);
  const optionRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const selectedIndex = useMemo(
    () => options.findIndex((option) => option.value === value),
    [options, value],
  );

  const selectedOption = selectedIndex >= 0 ? options[selectedIndex] : null;

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    function handleOutsidePointer(event: MouseEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        setIsOpen(false);
      }
    }

    document.addEventListener("mousedown", handleOutsidePointer);
    return () => {
      document.removeEventListener("mousedown", handleOutsidePointer);
    };
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    const preferredIndex = selectedIndex >= 0 ? selectedIndex : 0;
    const optionElement = optionRefs.current[preferredIndex];
    optionElement?.focus();
  }, [isOpen, selectedIndex]);

  function closeAndFocusTrigger() {
    setIsOpen(false);
    buttonRef.current?.focus();
  }

  function commitSelection(nextValue: string) {
    onValueChange(nextValue);
    closeAndFocusTrigger();
  }

  function handleTriggerKeyDown(event: ReactKeyboardEvent<HTMLButtonElement>) {
    if (disabled) {
      return;
    }

    if (
      event.key === "Enter" ||
      event.key === " " ||
      event.key === "ArrowDown" ||
      event.key === "ArrowUp"
    ) {
      event.preventDefault();
      setIsOpen(true);
    }
  }

  function handleListKeyDown(event: ReactKeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      closeAndFocusTrigger();
      return;
    }

    const activeElement = document.activeElement as HTMLButtonElement | null;
    const currentIndex = optionRefs.current.findIndex(
      (optionElement) => optionElement === activeElement,
    );

    if (event.key === "ArrowDown") {
      event.preventDefault();
      const nextIndex =
        currentIndex < 0 ? 0 : Math.min(currentIndex + 1, options.length - 1);
      optionRefs.current[nextIndex]?.focus();
      return;
    }

    if (event.key === "ArrowUp") {
      event.preventDefault();
      const previousIndex =
        currentIndex < 0 ? options.length - 1 : Math.max(currentIndex - 1, 0);
      optionRefs.current[previousIndex]?.focus();
    }
  }

  return (
    <div ref={containerRef} className={cn("relative", className)}>
      <input type="hidden" name={name} value={value} />
      <button
        id={id}
        ref={buttonRef}
        type="button"
        disabled={disabled}
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={isOpen}
        className={cn(
          "h-10 w-full rounded-(--radius) border border-border bg-background px-3 text-left text-sm text-foreground outline-none transition-colors focus-visible:border-accent disabled:cursor-not-allowed disabled:opacity-60",
          "inline-flex items-center justify-between gap-2",
        )}
        onClick={() => setIsOpen((previousState) => !previousState)}
        onKeyDown={handleTriggerKeyDown}
      >
        <span className={cn(!selectedOption && "text-foreground/70")}>
          {selectedOption?.label ?? placeholder}
        </span>
        <ChevronDown
          className={cn(
            "h-4 w-4 shrink-0 text-foreground/70 transition-transform",
            isOpen && "rotate-180",
          )}
          aria-hidden
        />
      </button>

      {isOpen ? (
        <div
          role="listbox"
          tabIndex={-1}
          className={cn(
            "absolute z-40 mt-1 max-h-64 w-full overflow-auto rounded-(--radius)",
            "border border-border bg-surface p-1 shadow-[0_20px_60px_-30px_rgba(0,0,0,0.9)]",
          )}
          onKeyDown={handleListKeyDown}
        >
          {options.map((option, index) => {
            const isSelected = option.value === value;
            return (
              <button
                key={option.value}
                ref={(element) => {
                  optionRefs.current[index] = element;
                }}
                type="button"
                role="option"
                aria-selected={isSelected}
                disabled={option.disabled}
                className={cn(
                  "flex w-full items-start justify-between rounded-[calc(var(--radius)-4px)] px-2.5 py-2 text-left text-sm",
                  "transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent/70",
                  "disabled:cursor-not-allowed disabled:opacity-60",
                  isSelected
                    ? "bg-accent/15 text-foreground"
                    : "text-foreground/85 hover:bg-background/80",
                )}
                onClick={() => commitSelection(option.value)}
              >
                <span className="space-y-0.5">
                  <span className="block">{option.label}</span>
                  {option.description ? (
                    <span className="block text-xs text-foreground/60">
                      {option.description}
                    </span>
                  ) : null}
                </span>
                {isSelected ? (
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden />
                ) : null}
              </button>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
