"use client";

import { Palette, RefreshCcw } from "lucide-react";

import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
} from "@/components/ui";
import { useTheme } from "@/theme/ThemeProvider";
import type { ThemeColorKey } from "@/theme/types";

const ESSENTIAL_COLOR_FIELDS: Array<{ key: ThemeColorKey; label: string }> = [
  { key: "background", label: "Background" },
  { key: "surface", label: "Cards" },
  { key: "foreground", label: "Text" },
  { key: "accent", label: "Action" },
  { key: "border", label: "Border" },
];

const RADIUS_OPTIONS = ["0.5rem", "0.75rem", "1rem"];

export function ThemeStudioPage() {
  const { theme, presets, setPreset, updateColor, setRadius, resetTheme } = useTheme();

  return (
    <section className="space-y-4">
      <h1 className="sr-only">Theme Studio</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90 shadow-[0_24px_60px_-34px_rgba(0,0,0,0.85)]">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Settings</p>
          <CardTitle className="flex items-center gap-2">
            <Palette className="h-5 w-5 text-accent" aria-hidden />
            Theme Studio
          </CardTitle>
          <CardDescription>
            Keep the workspace clean with a simple paper-style visual system.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          {presets.map((preset) => (
            <Button
              key={preset.id}
              variant={theme.id === preset.id ? "solid" : "outline"}
              onClick={() => setPreset(preset.id)}
            >
              {preset.name}
            </Button>
          ))}
          <Button variant="outline" onClick={resetTheme}>
            <RefreshCcw className="mr-2 h-4 w-4" aria-hidden />
            Reset
          </Button>
        </CardContent>
      </Card>

      <div className="grid gap-4 xl:grid-cols-[1.3fr_1fr]">
        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Core Colors</CardTitle>
            <CardDescription>
              Essential controls only. Advanced shades stay aligned with the selected preset.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-2">
            {ESSENTIAL_COLOR_FIELDS.map((field) => (
              <div
                key={field.key}
                className="flex items-center justify-between gap-3 rounded-(--radius) border border-border bg-background/85 px-3 py-2"
              >
                <Label htmlFor={`theme-color-${field.key}`}>{field.label}</Label>
                <div className="flex items-center gap-2">
                  <Input
                    id={`theme-color-${field.key}`}
                    readOnly
                    value={theme.colors[field.key]}
                    className="w-24 text-center font-mono text-xs uppercase"
                  />
                  <input
                    type="color"
                    aria-label={`${field.label} color picker`}
                    value={theme.colors[field.key]}
                    onChange={(event) => updateColor(field.key, event.target.value)}
                    className="h-9 w-9 cursor-pointer rounded-(--radius) border border-border bg-transparent"
                  />
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
          <CardHeader>
            <CardTitle className="text-base">Corner Radius</CardTitle>
            <CardDescription>Choose one shape for all cards and inputs.</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {RADIUS_OPTIONS.map((radius) => (
              <Button
                key={radius}
                variant={theme.radius === radius ? "solid" : "outline"}
                onClick={() => setRadius(radius)}
              >
                {radius}
              </Button>
            ))}
          </CardContent>
        </Card>
      </div>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Preview</CardTitle>
          <CardDescription>Changes apply instantly across dashboard modules.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 rounded-(--radius) border border-border bg-background p-4 md:grid-cols-2">
            <div className="rounded-(--radius) border border-border bg-surface p-4">
              <h3 className="text-base font-semibold text-surface-foreground">Inventory Alert</h3>
              <p className="mt-1 text-sm text-surface-foreground/70">
                Three products are below their reorder threshold.
              </p>
            </div>
            <div className="flex flex-col items-start gap-3 rounded-(--radius) border border-border bg-surface p-4">
              <p className="text-sm text-surface-foreground">Primary actions use this accent style.</p>
              <Button>Save Changes</Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </section>
  );
}
