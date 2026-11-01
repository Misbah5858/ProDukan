import { requestFile, requestJson } from "@/lib/api-client";
import type { ReportsOverviewResponse } from "@/types/reports";

export const REPORT_MODULES = ["sales", "inventory", "payroll"] as const;
export type ReportModule = (typeof REPORT_MODULES)[number];
export type ReportExportType = ReportModule | "audit";
export type ReportExportFormat = "csv" | "pdf";

interface ReportsQuery {
  periodDays?: number;
  start?: string;
  end?: string;
  modules?: ReportModule[];
}

function buildQuery({
  periodDays,
  start,
  end,
  modules,
}: ReportsQuery): string {
  const params = new URLSearchParams();
  if (periodDays !== undefined) {
    params.set("period_days", String(periodDays));
  }
  if (start && end) {
    params.set("start", start);
    params.set("end", end);
  }
  for (const moduleName of modules ?? []) {
    params.append("module", moduleName);
  }
  return params.toString();
}

export function fetchReportsOverviewRequest(
  periodDays: number,
): Promise<ReportsOverviewResponse> {
  return requestJson<ReportsOverviewResponse>(
    `/reports/overview?${buildQuery({ periodDays })}`,
    {
      method: "GET",
    },
  );
}

export function fetchReportsOverviewRangeRequest(
  query: ReportsQuery,
): Promise<ReportsOverviewResponse> {
  return requestJson<ReportsOverviewResponse>(
    `/reports/overview?${buildQuery(query)}`,
    {
      method: "GET",
    },
  );
}

export async function downloadReportExportRequest(
  query: ReportsQuery & {
    exportType: ReportExportType;
    exportFormat: ReportExportFormat;
  },
): Promise<void> {
  const queryString = buildQuery(query);
  const exportParams = new URLSearchParams(queryString);
  exportParams.set("type", query.exportType);
  exportParams.set("format", query.exportFormat);

  const downloaded = await requestFile(
    `/reports/export?${exportParams.toString()}`,
    { method: "GET" },
  );

  const objectUrl = URL.createObjectURL(downloaded.blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = downloaded.filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objectUrl);
}
