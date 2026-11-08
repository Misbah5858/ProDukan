const SHOP_SLUG_PATTERN = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
const RESERVED_SUBDOMAINS = new Set(["www", "app", "api", "admin"]);
const STORE_ROOT_DOMAIN = (process.env.NEXT_PUBLIC_STORE_ROOT_DOMAIN ?? "local")
  .trim()
  .toLowerCase();
const STORE_SCHEME = (
  process.env.NEXT_PUBLIC_STORE_SCHEME ??
  (STORE_ROOT_DOMAIN === "local" ? "http" : "https")
)
  .trim()
  .toLowerCase();

function normalizeHost(rawHost: string | null | undefined): string | null {
  if (!rawHost) {
    return null;
  }

  const trimmed = rawHost.trim().toLowerCase();
  if (!trimmed) {
    return null;
  }

  if (trimmed.includes(":")) {
    const [hostWithoutPort] = trimmed.split(":");
    return hostWithoutPort || null;
  }

  return trimmed;
}

export function normalizeShopSlug(
  rawSlug: string | null | undefined,
): string | null {
  if (!rawSlug) {
    return null;
  }

  const normalizedSlug = rawSlug.trim().toLowerCase();
  if (!normalizedSlug) {
    return null;
  }

  if (!SHOP_SLUG_PATTERN.test(normalizedSlug)) {
    return null;
  }

  if (RESERVED_SUBDOMAINS.has(normalizedSlug)) {
    return null;
  }

  return normalizedSlug;
}

export function resolveShopSlugFromHost(
  rawHost: string | null | undefined,
): string | null {
  const host = normalizeHost(rawHost);
  if (!host) {
    return null;
  }

  if (host.endsWith(".localhost")) {
    const candidate = host.slice(0, -".localhost".length);
    if (candidate.includes(".")) {
      return null;
    }

    return normalizeShopSlug(candidate);
  }

  if (!STORE_ROOT_DOMAIN || host === STORE_ROOT_DOMAIN) {
    return null;
  }

  const rootSuffix = `.${STORE_ROOT_DOMAIN}`;
  if (!host.endsWith(rootSuffix)) {
    return null;
  }

  const candidate = host.slice(0, -rootSuffix.length);
  if (candidate.includes(".")) {
    return null;
  }

  return normalizeShopSlug(candidate);
}

export function toSafeHexColor(
  colorValue: string | null | undefined,
  fallback: string,
): string {
  const normalizedColor = (colorValue ?? "").trim().toLowerCase();
  if (/^#[0-9a-f]{6}$/.test(normalizedColor)) {
    return normalizedColor;
  }

  return fallback;
}

export function getStorefrontHost(subdomain: string): string {
  const safeSubdomain =
    normalizeShopSlug(subdomain) ?? subdomain.trim().toLowerCase();
  return `${safeSubdomain}.${STORE_ROOT_DOMAIN}`;
}

export function getStorefrontUrl(subdomain: string): string {
  return `${STORE_SCHEME}://${getStorefrontHost(subdomain)}`;
}
