export interface WebsiteTemplateSummary {
  key: string;
  name: string;
  description: string;
  preview_tagline: string;
}

export interface WebsiteTemplatesResponse {
  items: WebsiteTemplateSummary[];
}

export type WebsiteSectionType = "products" | "cta" | "text" | "image";

export interface WebsiteSection {
  id: string;
  type: WebsiteSectionType;
  title: string;
  subtitle: string | null;
  content: string | null;
  cta_label: string | null;
  cta_href: string | null;
  image_url: string | null;
  image_alt: string | null;
  product_names: string[];
}

export interface WebsiteConfig {
  shop_id: string;
  subdomain: string;
  live_url: string;
  template_key: string;
  website_title: string;
  hero_title: string;
  hero_subtitle: string;
  about_text: string;
  contact_phone: string;
  contact_whatsapp: string | null;
  sections: WebsiteSection[];
  primary_color: string;
  accent_color: string;
  is_published: boolean;
}

export interface WebsiteConfigUpdatePayload {
  website_title: string;
  hero_title: string;
  hero_subtitle: string;
  about_text: string;
  contact_phone: string;
  contact_whatsapp: string | null;
  sections: WebsiteSection[];
  primary_color?: string | null;
  accent_color?: string | null;
}

export interface WebsiteTemplateSelectPayload {
  template_key: string;
}

export interface WebsitePublishPayload {
  is_published: boolean;
}
