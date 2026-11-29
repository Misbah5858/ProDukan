import type { MetadataRoute } from "next";

import { SITE_URL } from "@/lib/site";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: ["/api/", "/dashboard/", "/login", "/signup", "/customization"],
      },
    ],
    sitemap: `${SITE_URL.origin}/sitemap.xml`,
    host: SITE_URL.origin,
  };
}
