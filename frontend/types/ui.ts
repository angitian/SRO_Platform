export interface NavItem {
  title: string;
  href: string;
  icon: string;
  disabled?: boolean;
}

export interface BreadcrumbItem {
  title: string;
  href: string;
}

export interface ChartData {
  label: string;
  value: number;
  timestamp?: string;
}

export interface TabItem {
  id: string;
  label: string;
  content: React.ReactNode;
}

export interface ToastMessage {
  id: string;
  title: string;
  description?: string;
  variant?: "default" | "destructive" | "success" | "warning";
}
