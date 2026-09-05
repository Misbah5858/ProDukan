import type { Metadata } from "next";

function resolveSiteUrl(): URL {
  try {
    return new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://produkan.app");
  } catch {
    return new URL("https://produkan.app");
  }
}

export const SITE_URL = resolveSiteUrl();
export const SITE_NAME = "ProDukan";
export const SITE_TITLE = "ProDukan — Shop software for Pakistan";
export const SITE_DESCRIPTION =
  "Run stock, sales, payroll, staff access, reports, and your shop page from one browser-based workspace built for Pakistani shops.";

const rawWhatsAppNumber = (process.env.NEXT_PUBLIC_WHATSAPP_NUMBER ?? "").replace(
  /[^\d]/g,
  "",
);

export const WHATSAPP_NUMBER = rawWhatsAppNumber;
export const WHATSAPP_URL = rawWhatsAppNumber
  ? `https://wa.me/${rawWhatsAppNumber}?text=${encodeURIComponent(
      "Assalam-o-Alaikum, I want to know more about ProDukan for my shop.",
    )}`
  : null;

export const marketingMetadata: Metadata = {
  metadataBase: SITE_URL,
  title: {
    default: SITE_TITLE,
    template: "%s | ProDukan",
  },
  description: SITE_DESCRIPTION,
  applicationName: SITE_NAME,
  category: "business",
  keywords: [
    "shop software Pakistan",
    "inventory software",
    "sales software",
    "payroll software",
    "shop management",
    "ProDukan",
  ],
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    locale: "en_PK",
    url: "/",
    siteName: SITE_NAME,
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    images: [
      {
        url: "/og.png",
        width: 1200,
        height: 630,
        alt: "ProDukan — stock, sales, payroll, and reports in one place",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    images: ["/og.png"],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  },
  icons: {
    icon: "/favicon.ico",
  },
};

export function storefrontMetadata(): Metadata {
  return {
    title: { absolute: "Shop storefront" },
    description: "Browse this shop's products and contact the shop directly.",
    robots: {
      index: true,
      follow: true,
    },
    openGraph: {
      type: "website",
      title: "Shop storefront",
      description: "Browse this shop's products and contact the shop directly.",
    },
  };
}
