import { headers } from "next/headers";
import type { Metadata } from "next";

import { MarketingHome } from "@/components/landing/marketing-home";
import {
  PublicStorefront,
  StorefrontUnavailable,
} from "@/components/storefront/public-storefront";
import { fetchPublishedWebsiteBySlug } from "@/lib/public-website-server";
import { marketingMetadata, storefrontMetadata } from "@/lib/site";
import { resolveShopSlugFromHost } from "@/lib/storefront";

async function getShopSlug(): Promise<string | null> {
  const requestHeaders = await headers();
  return resolveShopSlugFromHost(
    requestHeaders.get("x-forwarded-host") ?? requestHeaders.get("host"),
  );
}

export async function generateMetadata(): Promise<Metadata> {
  const shopSlug = await getShopSlug();
  return shopSlug ? storefrontMetadata() : marketingMetadata;
}

export default async function Home() {
  const shopSlug = await getShopSlug();

  if (!shopSlug) {
    return <MarketingHome />;
  }

  const websiteConfig = await fetchPublishedWebsiteBySlug(shopSlug);
  if (!websiteConfig) {
    return <StorefrontUnavailable shopSlug={shopSlug} mode="live" />;
  }

  return <PublicStorefront config={websiteConfig} mode="live" />;
}
