import type { UserRole } from "@/types/auth";

export const MANAGER_ROLES: UserRole[] = ["owner", "manager"];

export function canManage(role: UserRole | undefined): boolean {
  return role === "owner" || role === "manager";
}

const MANAGER_ONLY_PATHS = [
  "/dashboard/payroll",
  "/dashboard/reports",
  "/dashboard/notifications",
  "/dashboard/customization",
];

const OWNER_ONLY_PATHS = ["/dashboard/team", "/dashboard/audit"];

function matchesPath(pathname: string, paths: string[]): boolean {
  return paths.some(
    (path) => pathname === path || pathname.startsWith(`${path}/`),
  );
}

export function isPathForbidden(pathname: string, role: UserRole): boolean {
  if (role === "owner") {
    return false;
  }

  if (matchesPath(pathname, OWNER_ONLY_PATHS)) {
    return true;
  }

  return !canManage(role) && matchesPath(pathname, MANAGER_ONLY_PATHS);
}
