import { normalizeShopSlug } from "@/lib/storefront";
import type { WebsiteConfig } from "@/types/website";

const API_BASE_URL = (
  process.env.API_INTERNAL_BASE_URL ??
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

function isWebsiteConfig(payload: unknown): payload is WebsiteConfig {
  if (!payload || typeof payload !== "object") {
    return false;
  }

  const candidate = payload as Record<string, unknown>;

  return (
    typeof candidate.shop_id === "string" &&
    typeof candidate.subdomain === "string" &&
    typeof candidate.live_url === "string" &&
    typeof candidate.template_key === "string" &&
    typeof candidate.website_title === "string" &&
    typeof candidate.hero_title === "string" &&
    typeof candidate.hero_subtitle === "string" &&
    typeof candidate.about_text === "string" &&
    typeof candidate.contact_phone === "string" &&
    (candidate.contact_whatsapp === null ||
      typeof candidate.contact_whatsapp === "string") &&
    Array.isArray(candidate.sections) &&
    candidate.sections.every((section) => {
      if (!section || typeof section !== "object") {
        return false;
      }

      const sectionCandidate = section as Record<string, unknown>;
      const typeValue = sectionCandidate.type;
      return (
        typeof sectionCandidate.id === "string" &&
        (typeValue === "products" ||
          typeValue === "cta" ||
          typeValue === "text" ||
          typeValue === "image") &&
        typeof sectionCandidate.title === "string" &&
        (sectionCandidate.subtitle === null ||
          typeof sectionCandidate.subtitle === "string") &&
        (sectionCandidate.content === null ||
          typeof sectionCandidate.content === "string") &&
        (sectionCandidate.cta_label === null ||
          typeof sectionCandidate.cta_label === "string") &&
        (sectionCandidate.cta_href === null ||
          typeof sectionCandidate.cta_href === "string") &&
        (sectionCandidate.image_url === null ||
          typeof sectionCandidate.image_url === "string") &&
        (sectionCandidate.image_alt === null ||
          typeof sectionCandidate.image_alt === "string") &&
        Array.isArray(sectionCandidate.product_names) &&
        sectionCandidate.product_names.every((item) => typeof item === "string")
      );
    }) &&
    typeof candidate.primary_color === "string" &&
    typeof candidate.accent_color === "string" &&
    typeof candidate.is_published === "boolean"
  );
}

export async function fetchPublishedWebsiteBySlug(
  rawSlug: string,
): Promise<WebsiteConfig | null> {
  const safeSlug = normalizeShopSlug(rawSlug);
  if (!safeSlug) {
    return null;
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/website/public/${encodeURIComponent(safeSlug)}`,
      {
        method: "GET",
        cache: "no-store",
      },
    );

    if (!response.ok) {
      return null;
    }

    const payload: unknown = await response.json();
    if (!isWebsiteConfig(payload)) {
      return null;
    }

    return payload;
  } catch {
    return null;
  }
}
