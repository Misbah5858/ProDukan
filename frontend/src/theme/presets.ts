import type { ThemeConfig } from "@/theme/types";

export const THEME_PRESETS: ThemeConfig[] = [
  {
    id: "paper",
    name: "Paper Mono",
    colors: {
      background: "#f5f4ef",
      foreground: "#151515",
      surface: "#ffffff",
      surfaceForeground: "#111111",
      accent: "#111111",
      accentForeground: "#f8f8f8",
      border: "#d6d2c8",
      muted: "#ece8de",
    },
    radius: "0.75rem",
  },
  {
    id: "charcoal",
    name: "Charcoal",
    colors: {
      background: "#0b0b0b",
      foreground: "#f5f5f5",
      surface: "#141414",
      surfaceForeground: "#f3f3f3",
      accent: "#f2f2f2",
      accentForeground: "#121212",
      border: "#2b2b2b",
      muted: "#1d1d1d",
    },
    radius: "0.75rem",
  },
  {
    id: "stone",
    name: "Stone",
    colors: {
      background: "#f1eee7",
      foreground: "#1b1b1b",
      surface: "#fbfaf7",
      surfaceForeground: "#1a1a1a",
      accent: "#2a2a2a",
      accentForeground: "#f6f6f6",
      border: "#d3cec3",
      muted: "#e7e2d8",
    },
    radius: "1rem",
  },
];
