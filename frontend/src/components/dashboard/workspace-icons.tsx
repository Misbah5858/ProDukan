import {
  BarChart3,
  Bell,
  ExternalLink,
  Globe,
  LayoutDashboard,
  Package,
  Paintbrush2,
  ScrollText,
  Settings,
  ShoppingCart,
  UsersRound,
} from "lucide-react";

import type { WorkspaceIconKey } from "@/components/dashboard/workspace-nav";

interface WorkspaceIconProps {
  iconKey: WorkspaceIconKey;
  className?: string;
}

export function WorkspaceIcon({ iconKey, className }: WorkspaceIconProps) {
  switch (iconKey) {
    case "overview":
      return <LayoutDashboard className={className} aria-hidden />;
    case "inventory":
      return <Package className={className} aria-hidden />;
    case "sales":
      return <ShoppingCart className={className} aria-hidden />;
    case "payroll":
      return <UsersRound className={className} aria-hidden />;
    case "reports":
      return <BarChart3 className={className} aria-hidden />;
    case "website":
      return <Globe className={className} aria-hidden />;
    case "notifications":
      return <Bell className={className} aria-hidden />;
    case "audit":
      return <ScrollText className={className} aria-hidden />;
    case "theme-studio":
      return <Paintbrush2 className={className} aria-hidden />;
    case "settings":
      return <Settings className={className} aria-hidden />;
    case "public-site":
      return <ExternalLink className={className} aria-hidden />;
    default:
      return <LayoutDashboard className={className} aria-hidden />;
  }
}
