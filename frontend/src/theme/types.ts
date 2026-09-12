export const THEME_COLOR_KEYS = [
  "background",
  "foreground",
  "surface",
  "surfaceForeground",
  "accent",
  "accentForeground",
  "border",
  "muted",
] as const;

export type ThemeColorKey = (typeof THEME_COLOR_KEYS)[number];

export type ThemeColors = Record<ThemeColorKey, string>;

export interface ThemeConfig {
  id: string;
  name: string;
  colors: ThemeColors;
  radius: string;
}
