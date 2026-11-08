"use client";

import {
  AlertCircle,
  ArrowDown,
  ArrowUp,
  ExternalLink,
  Globe,
  Paintbrush2,
  PlusCircle,
  RefreshCcw,
  Save,
  Send,
  Trash2,
} from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  Input,
  Label,
} from "@/components/ui";
import { useAuth } from "@/auth/AuthProvider";
import { ApiClientError } from "@/lib/api-client";
import { canManage } from "@/lib/access";
import {
  fetchWebsiteConfigRequest,
  fetchWebsiteTemplatesRequest,
  selectWebsiteTemplateRequest,
  setWebsitePublishStatusRequest,
  updateWebsiteConfigRequest,
} from "@/lib/website-client";
import type {
  WebsiteConfig,
  WebsiteConfigUpdatePayload,
  WebsiteSection,
  WebsiteSectionType,
  WebsiteTemplateSummary,
} from "@/types/website";

interface WebsiteFormState {
  websiteTitle: string;
  heroTitle: string;
  heroSubtitle: string;
  aboutText: string;
  contactPhone: string;
  contactWhatsapp: string;
  sections: WebsiteSection[];
}

interface LiveWebsiteAddress {
  displayHost: string;
  displayUrl: string;
  openHref: string;
}

const SECTION_TYPE_OPTIONS: Array<{ value: WebsiteSectionType; label: string }> = [
  { value: "products", label: "Products" },
  { value: "cta", label: "Call to Action" },
  { value: "text", label: "Text" },
  { value: "image", label: "Image" },
];

const SECTION_TYPE_LABELS: Record<WebsiteSectionType, string> = {
  products: "Products",
  cta: "Call to Action",
  text: "Text",
  image: "Image",
};

function createSectionId(type: WebsiteSectionType): string {
  const randomPart = Math.random().toString(36).slice(2, 8);
  return `${type}-${randomPart}`;
}

function createSectionTemplate(type: WebsiteSectionType): WebsiteSection {
  if (type === "products") {
    return {
      id: createSectionId("products"),
      type: "products",
      title: "Featured Products",
      subtitle: "Top picks for this week",
      content: null,
      cta_label: null,
      cta_href: null,
      image_url: null,
      image_alt: null,
      product_names: ["Top Item 1", "Top Item 2", "Top Item 3"],
    };
  }

  if (type === "cta") {
    return {
      id: createSectionId("cta"),
      type: "cta",
      title: "Special Offer",
      subtitle: null,
      content: "Call now to get this week's best offer.",
      cta_label: "Call Now",
      cta_href: "tel:+92-300-0000000",
      image_url: null,
      image_alt: null,
      product_names: [],
    };
  }

  if (type === "image") {
    return {
      id: createSectionId("image"),
      type: "image",
      title: "Store Image",
      subtitle: "Show customers your store or featured display",
      content: "Optional caption for this image.",
      cta_label: null,
      cta_href: null,
      image_url:
        "https://images.unsplash.com/photo-1556740714-a8395b3bf30f?auto=format&fit=crop&w=1200&q=80",
      image_alt: "Store shelves with featured items",
      product_names: [],
    };
  }

  return {
    id: createSectionId("text"),
    type: "text",
    title: "About Our Service",
    subtitle: null,
    content: "Share a short message that builds trust with your customers.",
    cta_label: null,
    cta_href: null,
    image_url: null,
    image_alt: null,
    product_names: [],
  };
}

function resolveLiveWebsiteAddress(config: WebsiteConfig): LiveWebsiteAddress {
  const currentHostname =
    typeof window === "undefined" ? "" : window.location.hostname.toLowerCase();
  const isLocalRuntime =
    currentHostname === "localhost" ||
    currentHostname.endsWith(".localhost") ||
    currentHostname.endsWith(".local");

  if (isLocalRuntime) {
    const localHost = `${config.subdomain}.local`;
    return {
      displayHost: localHost,
      displayUrl: `http://${localHost}`,
      openHref: `http://${localHost}`,
    };
  }

  try {
    const parsedUrl = new URL(config.live_url);
    return {
      displayHost: parsedUrl.host,
      displayUrl: config.live_url,
      openHref: config.live_url,
    };
  } catch {
    return {
      displayHost: `${config.subdomain}.local`,
      displayUrl: config.live_url,
      openHref: config.live_url,
    };
  }
}

function toFormState(config: WebsiteConfig): WebsiteFormState {
  return {
    websiteTitle: config.website_title,
    heroTitle: config.hero_title,
    heroSubtitle: config.hero_subtitle,
    aboutText: config.about_text,
    contactPhone: config.contact_phone,
    contactWhatsapp: config.contact_whatsapp ?? "",
    sections: config.sections.map((section) => ({
      ...section,
      image_url: section.image_url,
      image_alt: section.image_alt,
      product_names: [...section.product_names],
    })),
  };
}

function toPayload(formState: WebsiteFormState): WebsiteConfigUpdatePayload {
  return {
    website_title: formState.websiteTitle,
    hero_title: formState.heroTitle,
    hero_subtitle: formState.heroSubtitle,
    about_text: formState.aboutText,
    contact_phone: formState.contactPhone,
    contact_whatsapp: formState.contactWhatsapp.trim() || null,
    sections: formState.sections.map((section) => ({
      id: section.id,
      type: section.type,
      title: section.title.trim(),
      subtitle: section.subtitle?.trim() ? section.subtitle.trim() : null,
      content: section.content?.trim() ? section.content.trim() : null,
      cta_label: section.cta_label?.trim() ? section.cta_label.trim() : null,
      cta_href: section.cta_href?.trim() ? section.cta_href.trim() : null,
      image_url: section.image_url?.trim() ? section.image_url.trim() : null,
      image_alt: section.image_alt?.trim() ? section.image_alt.trim() : null,
      product_names: section.product_names
        .map((item) => item.trim())
        .filter((item) => item.length > 0),
    })),
  };
}

function hasAllowedPrefix(value: string, allowedPrefixes: string[]): boolean {
  return allowedPrefixes.some((prefix) => value.startsWith(prefix));
}

function validateSections(sections: WebsiteSection[]): string | null {
  for (const [index, section] of sections.entries()) {
    const sectionLabel = `Section ${index + 1} (${SECTION_TYPE_LABELS[section.type]})`;
    const normalizedTitle = section.title.trim();
    if (!normalizedTitle) {
      return `${sectionLabel}: title is required.`;
    }

    if (section.type === "products") {
      const hasProducts = section.product_names.some(
        (productName) => productName.trim().length > 0,
      );
      if (!hasProducts) {
        return `${sectionLabel}: add at least one product name.`;
      }
    }

    if (section.type === "cta") {
      const normalizedContent = section.content?.trim() ?? "";
      const normalizedLabel = section.cta_label?.trim() ?? "";
      const normalizedHref = section.cta_href?.trim() ?? "";

      if (!normalizedContent) {
        return `${sectionLabel}: content is required.`;
      }

      if (!!normalizedLabel !== !!normalizedHref) {
        return `${sectionLabel}: CTA label and link must be provided together.`;
      }

      if (
        normalizedHref &&
        !hasAllowedPrefix(normalizedHref, ["/", "http://", "https://", "tel:", "mailto:"])
      ) {
        return `${sectionLabel}: CTA link must start with /, http://, https://, tel:, or mailto:.`;
      }
    }

    if (section.type === "text") {
      const normalizedContent = section.content?.trim() ?? "";
      if (!normalizedContent) {
        return `${sectionLabel}: content is required.`;
      }
    }

    if (section.type === "image") {
      const normalizedImageUrl = section.image_url?.trim() ?? "";
      if (!normalizedImageUrl) {
        return `${sectionLabel}: image URL is required.`;
      }

      if (!hasAllowedPrefix(normalizedImageUrl, ["/", "http://", "https://"])) {
        return `${sectionLabel}: image URL must start with /, http://, or https://.`;
      }
    }
  }

  return null;
}

export function WebsiteModule() {
  const { session } = useAuth();
  const canEditWebsite = canManage(session?.user.role);
  const [config, setConfig] = useState<WebsiteConfig | null>(null);
  const [templates, setTemplates] = useState<WebsiteTemplateSummary[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [formState, setFormState] = useState<WebsiteFormState | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isPublishing, setIsPublishing] = useState(false);
  const [isApplyingTemplate, setIsApplyingTemplate] = useState(false);
  const [newSectionType, setNewSectionType] =
    useState<WebsiteSectionType>("products");

  const [actionError, setActionError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  function updateFormState(mutator: (current: WebsiteFormState) => WebsiteFormState) {
    setFormState((previousState) => {
      if (!previousState) {
        return previousState;
      }
      return mutator(previousState);
    });
  }

  function addSection() {
    updateFormState((previousState) => ({
      ...previousState,
      sections: [...previousState.sections, createSectionTemplate(newSectionType)],
    }));
  }

  function updateSectionAtIndex(
    sectionIndex: number,
    mutator: (section: WebsiteSection) => WebsiteSection,
  ) {
    updateFormState((previousState) => ({
      ...previousState,
      sections: previousState.sections.map((section, index) =>
        index === sectionIndex ? mutator(section) : section,
      ),
    }));
  }

  function moveSection(sectionIndex: number, direction: -1 | 1) {
    updateFormState((previousState) => {
      const nextIndex = sectionIndex + direction;
      if (nextIndex < 0 || nextIndex >= previousState.sections.length) {
        return previousState;
      }

      const sections = [...previousState.sections];
      const [movedSection] = sections.splice(sectionIndex, 1);
      sections.splice(nextIndex, 0, movedSection);

      return {
        ...previousState,
        sections,
      };
    });
  }

  function removeSection(sectionIndex: number) {
    updateFormState((previousState) => ({
      ...previousState,
      sections: previousState.sections.filter((_, index) => index !== sectionIndex),
    }));
  }

  const loadWebsiteModule = useCallback(async () => {
    setIsLoading(true);
    setLoadError(null);

    try {
      const [configResponse, templatesResponse] = await Promise.all([
        fetchWebsiteConfigRequest(),
        fetchWebsiteTemplatesRequest(),
      ]);
      setConfig(configResponse);
      setFormState(toFormState(configResponse));
      setTemplates(templatesResponse.items);
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to load website module right now.";
      setLoadError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadWebsiteModule();
  }, [loadWebsiteModule]);

  async function handleApplyTemplate(templateKey: string) {
    if (!config) {
      return;
    }

    setActionError(null);
    setActionMessage(null);
    setIsApplyingTemplate(true);

    try {
      const response = await selectWebsiteTemplateRequest({
        template_key: templateKey,
      });
      setConfig(response);
      setFormState(toFormState(response));
      setActionMessage("Template applied. Review and publish when ready.");
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to apply this template right now.";
      setActionError(message);
    } finally {
      setIsApplyingTemplate(false);
    }
  }

  async function handleSaveContent(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!formState || !config) {
      return;
    }

    const validationError = validateSections(formState.sections);
    if (validationError) {
      setActionError(validationError);
      setActionMessage(null);
      return;
    }

    setActionError(null);
    setActionMessage(null);
    setIsSaving(true);

    try {
      const response = await updateWebsiteConfigRequest(toPayload(formState));
      setConfig(response);
      setFormState(toFormState(response));
      setActionMessage("Website content saved.");
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to save website content right now.";
      setActionError(message);
    } finally {
      setIsSaving(false);
    }
  }

  async function handleTogglePublish() {
    if (!config) {
      return;
    }

    setActionError(null);
    setActionMessage(null);
    setIsPublishing(true);

    try {
      const response = await setWebsitePublishStatusRequest({
        is_published: !config.is_published,
      });
      setConfig(response);
      setFormState(toFormState(response));
      setActionMessage(
        response.is_published
          ? "Website published successfully."
          : "Website unpublished. Visitors will not see it now.",
      );
    } catch (error) {
      const message =
        error instanceof ApiClientError
          ? error.message
          : "Unable to update publish state right now.";
      setActionError(message);
    } finally {
      setIsPublishing(false);
    }
  }

  if (isLoading && !config) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Loading Website Module</CardTitle>
          <CardDescription>Preparing templates and website settings.</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (loadError && !config) {
    return (
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle>Website Module Unavailable</CardTitle>
          <CardDescription>{loadError}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={() => void loadWebsiteModule()} variant="outline">
            <RefreshCcw className="mr-2 h-4 w-4" aria-hidden />
            Retry
          </Button>
        </CardContent>
      </Card>
    );
  }

  if (!config || !formState) {
    return null;
  }

  const liveAddress = resolveLiveWebsiteAddress(config);

  return (
    <section className="space-y-4">
      <h1 className="sr-only">Website Builder</h1>
      <Card className="rounded-[calc(var(--radius)+10px)] border-border/80 bg-surface/90">
        <CardHeader className="space-y-2">
          <p className="text-xs uppercase tracking-[0.16em] text-foreground/65">Website Module</p>
          <CardTitle className="flex items-center gap-2">
            <Globe className="h-5 w-5 text-accent" aria-hidden />
            Subdomain Website Builder
          </CardTitle>
          <CardDescription>
            Your live shop website runs at {liveAddress.displayUrl}. Edit content, add sections, and publish instantly.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <span className="rounded-full border border-border bg-background/80 px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/70">
            Subdomain: {liveAddress.displayHost}
          </span>
          <span className="rounded-full border border-border bg-background/80 px-3 py-1 text-xs uppercase tracking-[0.12em] text-foreground/70">
            Status: {config.is_published ? "Live" : "Draft"}
          </span>
          {canEditWebsite ? (
            <Button type="button" variant="outline" onClick={handleTogglePublish} disabled={isPublishing}>
              <Send className="mr-2 h-4 w-4" aria-hidden />
              {isPublishing
                ? "Updating..."
                : config.is_published
                  ? "Unpublish Website"
                  : "Publish Website"}
            </Button>
          ) : null}
          <a
            href={liveAddress.openHref}
            target="_blank"
            rel="noreferrer"
            className="inline-flex h-10 items-center rounded-(--radius) border border-border bg-background/80 px-4 text-sm font-medium text-foreground"
          >
            <ExternalLink className="mr-2 h-4 w-4" aria-hidden />
            Open Live URL
          </a>
          <a
            href={`/shop/${config.subdomain}`}
            target="_blank"
            rel="noreferrer"
            className="inline-flex h-10 items-center rounded-(--radius) border border-border bg-background/80 px-4 text-sm font-medium text-foreground"
          >
            <ExternalLink className="mr-2 h-4 w-4" aria-hidden />
            Open Local Preview
          </a>
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Paintbrush2 className="h-4 w-4 text-accent" aria-hidden />
            Default Templates
          </CardTitle>
          <CardDescription>Pick a starter style then customize text and sections.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-3">
          {templates.map((template) => {
            const isActive = template.key === config.template_key;
            return (
              <div
                key={template.key}
                className="rounded-(--radius) border border-border/80 bg-background/70 p-3"
              >
                <p className="text-sm font-semibold text-foreground">{template.name}</p>
                <p className="mt-1 text-xs text-foreground/70">{template.description}</p>
                <p className="mt-2 text-xs text-foreground/65">{template.preview_tagline}</p>
                {canEditWebsite ? (
                  <Button
                    type="button"
                    variant={isActive ? "solid" : "outline"}
                    size="sm"
                    className="mt-3"
                    disabled={isApplyingTemplate}
                    onClick={() => void handleApplyTemplate(template.key)}
                  >
                    {isActive ? "Selected" : "Use Template"}
                  </Button>
                ) : isActive ? (
                  <p className="mt-3 text-xs uppercase tracking-[0.12em] text-foreground/65">
                    Selected
                  </p>
                ) : null}
              </div>
            );
          })}
        </CardContent>
      </Card>

      <Card className="rounded-[calc(var(--radius)+8px)] border-border/80 bg-surface/90">
        <CardHeader>
          <CardTitle className="text-base">Website Content Editor</CardTitle>
          <CardDescription>
            Keep content simple and clear for customers on your public storefront.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {!canEditWebsite ? (
            <p className="mb-3 rounded-(--radius) border border-border/80 bg-background/60 p-3 text-sm text-foreground/70">
              Read-only: your role can view the website but not edit or publish it.
            </p>
          ) : null}
          <form className="space-y-3" onSubmit={handleSaveContent}>
            <fieldset disabled={!canEditWebsite} className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="website-title">Website Title</Label>
                <Input
                  id="website-title"
                  value={formState.websiteTitle}
                  onChange={(event) => {
                    updateFormState((previousState) => ({
                      ...previousState,
                      websiteTitle: event.target.value,
                    }));
                  }}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="website-hero-title">Hero Title</Label>
                <Input
                  id="website-hero-title"
                  value={formState.heroTitle}
                  onChange={(event) => {
                    updateFormState((previousState) => ({
                      ...previousState,
                      heroTitle: event.target.value,
                    }));
                  }}
                  required
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="website-hero-subtitle">Hero Subtitle</Label>
              <Input
                id="website-hero-subtitle"
                value={formState.heroSubtitle}
                onChange={(event) => {
                  updateFormState((previousState) => ({
                    ...previousState,
                    heroSubtitle: event.target.value,
                  }));
                }}
                required
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="website-about-text">About Text</Label>
              <textarea
                id="website-about-text"
                value={formState.aboutText}
                onChange={(event) => {
                  updateFormState((previousState) => ({
                    ...previousState,
                    aboutText: event.target.value,
                  }));
                }}
                className="min-h-28 w-full rounded-(--radius) border border-border bg-background px-3 py-2 text-sm text-foreground outline-none transition-colors focus-visible:border-accent"
                required
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="website-contact-phone">Phone</Label>
                <Input
                  id="website-contact-phone"
                  value={formState.contactPhone}
                  onChange={(event) => {
                    updateFormState((previousState) => ({
                      ...previousState,
                      contactPhone: event.target.value,
                    }));
                  }}
                  required
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="website-contact-whatsapp">WhatsApp</Label>
                <Input
                  id="website-contact-whatsapp"
                  value={formState.contactWhatsapp}
                  onChange={(event) => {
                    updateFormState((previousState) => ({
                      ...previousState,
                      contactWhatsapp: event.target.value,
                    }));
                  }}
                />
              </div>
            </div>

            <div className="space-y-3 rounded-(--radius) border border-border/80 bg-background/60 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-sm font-semibold text-foreground">Store Sections</p>
                  <p className="text-xs text-foreground/65">
                    Add and arrange sections like products, call-to-action, and text blocks.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    aria-label="New section type"
                    value={newSectionType}
                    onChange={(event) => {
                      setNewSectionType(event.target.value as WebsiteSectionType);
                    }}
                    className="h-9 rounded-(--radius) border border-border bg-background px-2 text-sm text-foreground"
                  >
                    {SECTION_TYPE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                  <Button type="button" variant="outline" size="sm" onClick={addSection}>
                    <PlusCircle className="mr-2 h-4 w-4" aria-hidden />
                    Add Section
                  </Button>
                </div>
              </div>

              {formState.sections.length === 0 ? (
                <p className="text-sm text-foreground/70">No sections yet. Add one to start building your storefront.</p>
              ) : (
                <div className="space-y-3">
                  {formState.sections.map((section, sectionIndex) => (
                    <div
                      key={`${section.id}-${sectionIndex}`}
                      className="space-y-3 rounded-(--radius) border border-border bg-background/80 p-3"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="text-xs uppercase tracking-[0.12em] text-foreground/65">
                          Section {sectionIndex + 1}: {SECTION_TYPE_LABELS[section.type]}
                        </p>
                        <div className="flex items-center gap-1">
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            disabled={sectionIndex === 0}
                            aria-label={`Move section ${sectionIndex + 1} up`}
                            onClick={() => moveSection(sectionIndex, -1)}
                          >
                            <ArrowUp className="h-4 w-4" aria-hidden />
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            disabled={sectionIndex === formState.sections.length - 1}
                            aria-label={`Move section ${sectionIndex + 1} down`}
                            onClick={() => moveSection(sectionIndex, 1)}
                          >
                            <ArrowDown className="h-4 w-4" aria-hidden />
                          </Button>
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            aria-label={`Remove section ${sectionIndex + 1}`}
                            onClick={() => removeSection(sectionIndex)}
                          >
                            <Trash2 className="h-4 w-4" aria-hidden />
                          </Button>
                        </div>
                      </div>

                      <div className="grid gap-3 md:grid-cols-2">
                        <div className="space-y-1.5">
                          <Label htmlFor={`section-type-${sectionIndex}`}>Section Type</Label>
                          <select
                            id={`section-type-${sectionIndex}`}
                            value={section.type}
                            onChange={(event) => {
                              const nextType = event.target.value as WebsiteSectionType;
                              updateSectionAtIndex(sectionIndex, (previousSection) => {
                                const templateSection = createSectionTemplate(nextType);
                                return {
                                  ...templateSection,
                                  id: previousSection.id,
                                  title: previousSection.title,
                                };
                              });
                            }}
                            className="h-10 w-full rounded-(--radius) border border-border bg-background px-3 text-sm text-foreground"
                          >
                            {SECTION_TYPE_OPTIONS.map((option) => (
                              <option key={option.value} value={option.value}>
                                {option.label}
                              </option>
                            ))}
                          </select>
                        </div>

                        <div className="space-y-1.5">
                          <Label htmlFor={`section-title-${sectionIndex}`}>Section Title</Label>
                          <Input
                            id={`section-title-${sectionIndex}`}
                            value={section.title}
                            onChange={(event) => {
                              updateSectionAtIndex(sectionIndex, (previousSection) => ({
                                ...previousSection,
                                title: event.target.value,
                              }));
                            }}
                            required
                          />
                        </div>
                      </div>

                      <div className="space-y-1.5">
                        <Label htmlFor={`section-subtitle-${sectionIndex}`}>Section Subtitle</Label>
                        <Input
                          id={`section-subtitle-${sectionIndex}`}
                          value={section.subtitle ?? ""}
                          onChange={(event) => {
                            updateSectionAtIndex(sectionIndex, (previousSection) => ({
                              ...previousSection,
                              subtitle: event.target.value,
                            }));
                          }}
                        />
                      </div>

                      {section.type === "products" ? (
                        <div className="space-y-1.5">
                          <Label htmlFor={`section-products-${sectionIndex}`}>
                            Product Names (one per line)
                          </Label>
                          <textarea
                            id={`section-products-${sectionIndex}`}
                            value={section.product_names.join("\n")}
                            onChange={(event) => {
                              const nextProducts = event.target.value
                                .split("\n")
                                .map((item) => item.trim())
                                .filter((item) => item.length > 0);

                              updateSectionAtIndex(sectionIndex, (previousSection) => ({
                                ...previousSection,
                                product_names: nextProducts,
                              }));
                            }}
                            className="min-h-24 w-full rounded-(--radius) border border-border bg-background px-3 py-2 text-sm text-foreground outline-none transition-colors focus-visible:border-accent"
                          />
                        </div>
                      ) : (
                        <div className="space-y-1.5">
                          <Label htmlFor={`section-content-${sectionIndex}`}>
                            {section.type === "image"
                              ? "Image Caption (optional)"
                              : "Section Content"}
                          </Label>
                          <textarea
                            id={`section-content-${sectionIndex}`}
                            value={section.content ?? ""}
                            onChange={(event) => {
                              updateSectionAtIndex(sectionIndex, (previousSection) => ({
                                ...previousSection,
                                content: event.target.value,
                              }));
                            }}
                            className="min-h-24 w-full rounded-(--radius) border border-border bg-background px-3 py-2 text-sm text-foreground outline-none transition-colors focus-visible:border-accent"
                          />
                        </div>
                      )}

                      {section.type === "image" ? (
                        <div className="grid gap-3 md:grid-cols-2">
                          <div className="space-y-1.5 md:col-span-2">
                            <Label htmlFor={`section-image-url-${sectionIndex}`}>Image URL</Label>
                            <Input
                              id={`section-image-url-${sectionIndex}`}
                              value={section.image_url ?? ""}
                              onChange={(event) => {
                                updateSectionAtIndex(sectionIndex, (previousSection) => ({
                                  ...previousSection,
                                  image_url: event.target.value,
                                }));
                              }}
                              placeholder="https://example.com/your-image.jpg"
                              required
                            />
                          </div>
                          <div className="space-y-1.5 md:col-span-2">
                            <Label htmlFor={`section-image-alt-${sectionIndex}`}>
                              Image Alt Text
                            </Label>
                            <Input
                              id={`section-image-alt-${sectionIndex}`}
                              value={section.image_alt ?? ""}
                              onChange={(event) => {
                                updateSectionAtIndex(sectionIndex, (previousSection) => ({
                                  ...previousSection,
                                  image_alt: event.target.value,
                                }));
                              }}
                              placeholder="Describe the image for accessibility"
                            />
                          </div>
                        </div>
                      ) : null}

                      {section.type === "cta" ? (
                        <div className="grid gap-3 md:grid-cols-2">
                          <div className="space-y-1.5">
                            <Label htmlFor={`section-cta-label-${sectionIndex}`}>CTA Label</Label>
                            <Input
                              id={`section-cta-label-${sectionIndex}`}
                              value={section.cta_label ?? ""}
                              onChange={(event) => {
                                updateSectionAtIndex(sectionIndex, (previousSection) => ({
                                  ...previousSection,
                                  cta_label: event.target.value,
                                }));
                              }}
                            />
                          </div>
                          <div className="space-y-1.5">
                            <Label htmlFor={`section-cta-link-${sectionIndex}`}>CTA Link</Label>
                            <Input
                              id={`section-cta-link-${sectionIndex}`}
                              value={section.cta_href ?? ""}
                              onChange={(event) => {
                                updateSectionAtIndex(sectionIndex, (previousSection) => ({
                                  ...previousSection,
                                  cta_href: event.target.value,
                                }));
                              }}
                            />
                          </div>
                        </div>
                      ) : null}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <Button type="submit" disabled={isSaving}>
              <Save className="mr-2 h-4 w-4" aria-hidden />
              {isSaving ? "Saving..." : "Save Website Content"}
            </Button>

            {actionError ? (
              <p className="inline-flex items-center gap-1 text-sm text-danger">
                <AlertCircle className="h-4 w-4" aria-hidden />
                {actionError}
              </p>
            ) : null}

            {actionMessage ? (
              <p className="inline-flex items-center gap-1 text-sm text-success">
                <Globe className="h-4 w-4" aria-hidden />
                {actionMessage}
              </p>
            ) : null}
            </fieldset>
          </form>
        </CardContent>
      </Card>

      {loadError ? (
        <p className="inline-flex items-center gap-1 text-sm text-warning">
          <AlertCircle className="h-4 w-4" aria-hidden />
          {loadError}
        </p>
      ) : null}
    </section>
  );
}
