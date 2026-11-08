import { requestJson } from "@/lib/api-client";
import type {
  WebsiteConfig,
  WebsiteConfigUpdatePayload,
  WebsitePublishPayload,
  WebsiteTemplateSelectPayload,
  WebsiteTemplatesResponse,
} from "@/types/website";

export function fetchWebsiteTemplatesRequest(): Promise<WebsiteTemplatesResponse> {
  return requestJson<WebsiteTemplatesResponse>("/website/templates", {
    method: "GET",
  });
}

export function fetchWebsiteConfigRequest(): Promise<WebsiteConfig> {
  return requestJson<WebsiteConfig>("/website/config", {
    method: "GET",
  });
}

export function updateWebsiteConfigRequest(
  payload: WebsiteConfigUpdatePayload,
): Promise<WebsiteConfig> {
  return requestJson<WebsiteConfig>("/website/config", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function selectWebsiteTemplateRequest(
  payload: WebsiteTemplateSelectPayload,
): Promise<WebsiteConfig> {
  return requestJson<WebsiteConfig>("/website/template", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function setWebsitePublishStatusRequest(
  payload: WebsitePublishPayload,
): Promise<WebsiteConfig> {
  return requestJson<WebsiteConfig>("/website/publish", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}
