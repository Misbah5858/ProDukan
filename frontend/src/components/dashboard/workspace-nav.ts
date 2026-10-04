import type { UserRole } from "@/types/auth";

export type WorkspaceNavStatus = "ready" | "coming-soon";

export type WorkspaceIconKey =
  | "overview"
  | "inventory"
  | "sales"
  | "payroll"
  | "reports"
  | "website"
  | "notifications"
  | "audit"
  | "theme-studio"
  | "settings"
  | "public-site";

export interface WorkspaceNavItem {
  key: string;
  label: string;
  href: string;
  status: WorkspaceNavStatus;
  iconKey: WorkspaceIconKey;
  description: string;
  moduleSlug?: string;
  roles?: UserRole[];
}

export interface WorkspaceNavGroup {
  title: string;
  items: WorkspaceNavItem[];
}

export const WORKSPACE_NAV_GROUPS: WorkspaceNavGroup[] = [
  {
    title: "Main",
    items: [
      {
        key: "overview",
        label: "Overview",
        href: "/dashboard",
        status: "ready",
        iconKey: "overview",
        description: "Start here for your daily shop tasks.",
      },
      {
        key: "inventory",
        label: "Products",
        href: "/dashboard/inventory",
        moduleSlug: "inventory",
        status: "ready",
        iconKey: "inventory",
        description: "Manage items, prices, and stock levels.",
      },
      {
        key: "sales",
        label: "Orders",
        href: "/dashboard/sales",
        moduleSlug: "sales",
        status: "ready",
        iconKey: "sales",
        description: "Track sales, payments, and invoices.",
      },
      {
        key: "payroll",
        label: "Team & Payroll",
        href: "/dashboard/payroll",
        moduleSlug: "payroll",
        roles: ["owner", "manager"],
        status: "ready",
        iconKey: "payroll",
        description: "Handle staff records and salary cycles.",
      },
      {
        key: "reports",
        label: "Reports",
        href: "/dashboard/reports",
        moduleSlug: "reports",
        roles: ["owner", "manager"],
        status: "ready",
        iconKey: "reports",
        description: "See business performance and trends.",
      },
      {
        key: "notifications",
        label: "Notifications",
        href: "/dashboard/notifications",
        roles: ["owner", "manager"],
        status: "ready",
        iconKey: "notifications",
        description: "Review email delivery status for key shop events.",
      },
      {
        key: "website",
        label: "Website",
        href: "/dashboard/website",
        moduleSlug: "website",
        status: "ready",
        iconKey: "website",
        description: "Edit your public shop landing page.",
      },
    ],
  },
  {
    title: "Settings",
    items: [
      {
        key: "settings",
        label: "Profile & Settings",
        href: "/dashboard/settings",
        status: "ready",
        iconKey: "settings",
        description: "Update your profile, shop details, and preferences.",
      },
      {
        key: "theme-studio",
        label: "Theme Studio",
        href: "/dashboard/customization",
        roles: ["owner", "manager"],
        status: "ready",
        iconKey: "theme-studio",
        description: "Update colors and style for your workspace.",
      },
      {
        key: "team",
        label: "Staff & Roles",
        href: "/dashboard/team",
        roles: ["owner"],
        status: "ready",
        iconKey: "payroll",
        description: "Add managers and staff, then revoke access when needed.",
      },
      {
        key: "audit",
        label: "Audit Log",
        href: "/dashboard/audit",
        roles: ["owner"],
        status: "ready",
        iconKey: "audit",
        description: "Inspect the append-only trail of sensitive actions.",
      },
      {
        key: "public-site",
        label: "Public Site",
        href: "/",
        status: "ready",
        iconKey: "public-site",
        description: "Open your current public landing page.",
      },
    ],
  },
];

export const WORKSPACE_MODULE_ITEMS: WorkspaceNavItem[] =
  WORKSPACE_NAV_GROUPS.flatMap((group) => group.items).filter(
    (item) => item.moduleSlug,
  );

export function getWorkspaceModuleBySlug(
  moduleSlug: string,
): WorkspaceNavItem | null {
  return (
    WORKSPACE_MODULE_ITEMS.find((item) => item.moduleSlug === moduleSlug) ??
    null
  );
}

export function getVisibleNavGroups(role: UserRole): WorkspaceNavGroup[] {
  return WORKSPACE_NAV_GROUPS.map((group) => ({
    ...group,
    items: group.items.filter(
      (item) => !item.roles || item.roles.includes(role),
    ),
  })).filter((group) => group.items.length > 0);
}
