"use client";

import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { THEME_PRESETS } from "@/theme/presets";
import {
  THEME_COLOR_KEYS,
  type ThemeColorKey,
  type ThemeConfig,
} from "@/theme/types";

const STORAGE_KEY = "produkan-theme-config";
const DEFAULT_THEME = THEME_PRESETS[0];

interface ThemeContextValue {
  theme: ThemeConfig;
  presets: ThemeConfig[];
  setPreset: (presetId: string) => void;
  updateColor: (key: ThemeColorKey, color: string) => void;
  setRadius: (radius: string) => void;
  resetTheme: () => void;
}

const ThemeContext = createContext<ThemeContextValue | undefined>(undefined);

function cloneTheme(theme: ThemeConfig): ThemeConfig {
  return {
    ...theme,
    colors: { ...theme.colors },
  };
}

function isHexColor(value: string): boolean {
  return /^#([0-9a-fA-F]{6})$/.test(value);
}

function isValidRadius(value: string): boolean {
  return /^[0-9]+(\.[0-9]+)?rem$/.test(value);
}

function toCssVariableName(key: ThemeColorKey): string {
  return key.replace(/([A-Z])/g, "-$1").toLowerCase();
}

function relativeLuminance(hexColor: string): number {
  const channels = [1, 3, 5].map((offset) => {
    const channel = parseInt(hexColor.slice(offset, offset + 2), 16) / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
}

function applyTheme(theme: ThemeConfig): void {
  if (typeof document === "undefined") {
    return;
  }

  const root = document.documentElement;

  for (const key of THEME_COLOR_KEYS) {
    root.style.setProperty(`--${toCssVariableName(key)}`, theme.colors[key]);
  }

  root.style.setProperty("--radius", theme.radius);
  root.dataset.tone = relativeLuminance(theme.colors.background) > 0.5 ? "light" : "dark";
}

function readInitialTheme(): ThemeConfig {
  if (typeof window === "undefined") {
    return cloneTheme(DEFAULT_THEME);
  }

  const rawTheme = window.localStorage.getItem(STORAGE_KEY);

  if (!rawTheme) {
    return cloneTheme(DEFAULT_THEME);
  }

  try {
    const parsedTheme: unknown = JSON.parse(rawTheme);
    if (isValidThemeConfig(parsedTheme)) {
      return cloneTheme(parsedTheme);
    }
  } catch {
    window.localStorage.removeItem(STORAGE_KEY);
  }

  return cloneTheme(DEFAULT_THEME);
}

function isValidThemeConfig(value: unknown): value is ThemeConfig {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const candidate = value as Partial<ThemeConfig>;

  if (
    typeof candidate.id !== "string" ||
    typeof candidate.name !== "string" ||
    typeof candidate.radius !== "string" ||
    typeof candidate.colors !== "object" ||
    candidate.colors === null
  ) {
    return false;
  }

  if (!isValidRadius(candidate.radius)) {
    return false;
  }

  const colors = candidate.colors as Record<string, unknown>;

  for (const key of THEME_COLOR_KEYS) {
    if (typeof colors[key] !== "string" || !isHexColor(colors[key] as string)) {
      return false;
    }
  }

  return true;
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<ThemeConfig>(readInitialTheme);

  useEffect(() => {
    applyTheme(theme);

    if (typeof window === "undefined") {
      return;
    }

    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(theme));
  }, [theme]);

  const value = useMemo<ThemeContextValue>(
    () => ({
      theme,
      presets: THEME_PRESETS,
      setPreset: (presetId: string) => {
        const preset = THEME_PRESETS.find((entry) => entry.id === presetId);
        if (preset) {
          setTheme(cloneTheme(preset));
        }
      },
      updateColor: (key: ThemeColorKey, color: string) => {
        const normalizedColor = color.trim().toLowerCase();
        if (!isHexColor(normalizedColor)) {
          return;
        }

        setTheme((prevTheme) => ({
          ...prevTheme,
          colors: {
            ...prevTheme.colors,
            [key]: normalizedColor,
          },
        }));
      },
      setRadius: (radius: string) => {
        const normalizedRadius = radius.trim();
        if (!isValidRadius(normalizedRadius)) {
          return;
        }

        setTheme((prevTheme) => ({
          ...prevTheme,
          radius: normalizedRadius,
        }));
      },
      resetTheme: () => {
        setTheme(cloneTheme(DEFAULT_THEME));
      },
    }),
    [theme],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const context = useContext(ThemeContext);

  if (!context) {
    throw new Error("useTheme must be used within ThemeProvider");
  }

  return context;
}
