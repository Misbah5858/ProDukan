export interface InterfacePreferences {
  showLowStockAlerts: boolean;
}

const STORAGE_KEY = "produkan-interface-preferences";

export const DEFAULT_INTERFACE_PREFERENCES: InterfacePreferences = {
  showLowStockAlerts: true,
};

export function loadInterfacePreferences(): InterfacePreferences {
  if (typeof window === "undefined") {
    return DEFAULT_INTERFACE_PREFERENCES;
  }

  const rawPreferences = window.localStorage.getItem(STORAGE_KEY);
  if (!rawPreferences) {
    return DEFAULT_INTERFACE_PREFERENCES;
  }

  try {
    const parsed: unknown = JSON.parse(rawPreferences);
    if (typeof parsed !== "object" || parsed === null) {
      return DEFAULT_INTERFACE_PREFERENCES;
    }

    const candidate = parsed as Partial<InterfacePreferences>;
    return {
      showLowStockAlerts:
        typeof candidate.showLowStockAlerts === "boolean"
          ? candidate.showLowStockAlerts
          : DEFAULT_INTERFACE_PREFERENCES.showLowStockAlerts,
    };
  } catch {
    return DEFAULT_INTERFACE_PREFERENCES;
  }
}

export function saveInterfacePreferences(
  preferences: InterfacePreferences,
): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences));
}
