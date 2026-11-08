import {
  PublicStorefront,
  StorefrontUnavailable,
} from "@/components/storefront/public-storefront";
import { fetchPublishedWebsiteBySlug } from "@/lib/public-website-server";
import { normalizeShopSlug } from "@/lib/storefront";

interface ShopStorefrontPageProps {
  params: Promise<{
    slug: string;
  }>;
}

export default async function ShopStorefrontPage({
  params,
}: ShopStorefrontPageProps) {
  const { slug } = await params;
  const normalizedSlug = normalizeShopSlug(slug);

  if (!normalizedSlug) {
    return <StorefrontUnavailable shopSlug={slug} mode="preview" />;
  }

  const websiteConfig = await fetchPublishedWebsiteBySlug(normalizedSlug);
  if (!websiteConfig) {
    return <StorefrontUnavailable shopSlug={normalizedSlug} mode="preview" />;
  }

  return <PublicStorefront config={websiteConfig} mode="preview" />;
}
