import { SITE_DESCRIPTION, SITE_NAME, SITE_URL } from "@/lib/site";

import { LANDING_FAQ } from "@/components/landing/content";

export function LandingJsonLd() {
  const graph = [
    {
      "@type": "Organization",
      "@id": `${SITE_URL.origin}/#organization`,
      name: SITE_NAME,
      url: SITE_URL.origin,
      description: SITE_DESCRIPTION,
      logo: `${SITE_URL.origin}/favicon.ico`,
    },
    {
      "@type": "WebSite",
      "@id": `${SITE_URL.origin}/#website`,
      url: SITE_URL.origin,
      name: SITE_NAME,
      publisher: { "@id": `${SITE_URL.origin}/#organization` },
      inLanguage: "en-PK",
    },
    {
      "@type": "SoftwareApplication",
      "@id": `${SITE_URL.origin}/#software`,
      name: SITE_NAME,
      applicationCategory: "BusinessApplication",
      operatingSystem: "Web",
      description: SITE_DESCRIPTION,
      url: SITE_URL.origin,
      image: `${SITE_URL.origin}/og.png`,
    },
    {
      "@type": "WebPage",
      "@id": `${SITE_URL.origin}/#webpage`,
      url: SITE_URL.origin,
      name: "ProDukan — shop software for Pakistan",
      isPartOf: { "@id": `${SITE_URL.origin}/#website` },
      about: { "@id": `${SITE_URL.origin}/#software` },
      inLanguage: "en-PK",
    },
    {
      "@type": "FAQPage",
      "@id": `${SITE_URL.origin}/#faq`,
      mainEntity: LANDING_FAQ.map((faq) => ({
        "@type": "Question",
        name: faq.question,
        acceptedAnswer: {
          "@type": "Answer",
          text: faq.answer,
        },
      })),
    },
  ];

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{
        __html: JSON.stringify({ "@context": "https://schema.org", "@graph": graph }).replace(
          /</g,
          "\\u003c",
        ),
      }}
    />
  );
}
