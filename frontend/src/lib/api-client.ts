const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

interface ApiErrorBody {
  detail?: string;
}

export class ApiClientError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
  }
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  return typeof value === "object" && value !== null;
}

const REFRESH_EXCLUDED_PREFIXES = [
  "/auth/login",
  "/auth/refresh",
  "/auth/signup",
  "/auth/google",
  "/auth/logout",
  "/auth/password",
];

function shouldAttemptRefresh(path: string): boolean {
  return !REFRESH_EXCLUDED_PREFIXES.some((prefix) => path.startsWith(prefix));
}

let refreshPromise: Promise<boolean> | null = null;

async function refreshSession(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      cache: "no-store",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
    })
      .then((response) => response.ok)
      .catch(() => false)
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

async function sendRequest(path: string, init: RequestInit): Promise<Response> {
  return fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init.headers ?? {}),
    },
  });
}

function notifySessionExpired(): void {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("produkan:session-expired"));
  }
}

function fallbackMessage(status: number): string {
  if (status === 401) {
    return "Your session expired. Please sign in again.";
  }
  if (status === 403) {
    return "You do not have permission to do that.";
  }
  if (status === 409) {
    return "This action conflicts with existing data. Refresh and try again.";
  }
  if (status === 429) {
    return "Too many attempts. Please wait a minute and try again.";
  }
  return "Request failed";
}

export async function requestJson<T>(
  path: string,
  init: RequestInit,
): Promise<T> {
  let response = await sendRequest(path, init);

  if (response.status === 401 && shouldAttemptRefresh(path)) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await sendRequest(path, init);
    } else {
      notifySessionExpired();
    }
  }

  const rawBody = await response.text();
  const parsedBody: unknown = rawBody ? JSON.parse(rawBody) : null;

  if (!response.ok) {
    const detail =
      isApiErrorBody(parsedBody) && typeof parsedBody.detail === "string"
        ? parsedBody.detail
        : fallbackMessage(response.status);
    throw new ApiClientError(detail, response.status);
  }

  return parsedBody as T;
}

export interface DownloadedFile {
  blob: Blob;
  filename: string;
}

export async function requestFile(
  path: string,
  init: RequestInit,
): Promise<DownloadedFile> {
  let response = await sendRequest(path, init);

  if (response.status === 401 && shouldAttemptRefresh(path)) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await sendRequest(path, init);
    } else {
      notifySessionExpired();
    }
  }

  if (!response.ok) {
    let detail = fallbackMessage(response.status);
    try {
      const body: unknown = await response.json();
      if (isApiErrorBody(body) && typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      detail = fallbackMessage(response.status);
    }
    throw new ApiClientError(detail, response.status);
  }

  const disposition = response.headers.get("Content-Disposition") ?? "";
  const filenameMatch = disposition.match(/filename="([^"]+)"/);

  return {
    blob: await response.blob(),
    filename: filenameMatch?.[1] ?? "export",
  };
}
