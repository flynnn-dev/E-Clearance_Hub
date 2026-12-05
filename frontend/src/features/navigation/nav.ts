import {
  BarChart3,
  BookOpen,
  Building2,
  GraduationCap,
  ClipboardCheck,
  FileWarning,
  FolderInput,
  History,
  LayoutDashboard,
  QrCode,
  Receipt,
  ScrollText,
  Settings,
  UserRound,
  Users,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { AuthUser } from "../../types/auth";

export type NavItem = {
  label: string;
  to: string;
  icon: LucideIcon;
  detail: string;
  available: boolean;
};

const adminNav: NavItem[] = [
  {
    label: "Overview",
    to: "/dashboard",
    icon: LayoutDashboard,
    detail: "Here's your clearance system overview.",
    available: true,
  },
  {
    label: "Students",
    to: "/students",
    icon: GraduationCap,
    detail: "Search the student masterlist. Practice rows stay labeled until the Registrar API is configured.",
    available: true,
  },
  {
    label: "User Management",
    to: "/users",
    icon: Users,
    detail: "Create accounts and assign a role, office, or student ID.",
    available: true,
  },
  {
    label: "Office Management",
    to: "/offices",
    icon: Building2,
    detail: "The four institutional offices.",
    available: true,
  },
  {
    label: "Clearance Management",
    to: "/clearance",
    icon: ClipboardCheck,
    detail: "Review every office and the calculated overall status.",
    available: true,
  },
  {
    label: "Import Center",
    to: "/imports",
    icon: FolderInput,
    detail: "Upload Library XML and Accounting CSV files and inspect validation results.",
    available: true,
  },
  {
    label: "Import History",
    to: "/import-history",
    icon: History,
    detail: "Review all completed, partial, and failed import runs.",
    available: true,
  },
  {
    label: "Rejected Records",
    to: "/rejected",
    icon: FileWarning,
    detail: "Inspect rows and XML records rejected during validation.",
    available: true,
  },
  {
    label: "Reports",
    to: "/reports",
    icon: BarChart3,
    detail: "Download the clearance report as CSV, JSON, or XML.",
    available: true,
  },
  {
    label: "Audit Logs",
    to: "/audit-logs",
    icon: ScrollText,
    detail: "Sign-ins, clearance decisions, and finished imports.",
    available: true,
  },
  {
    label: "Calendar",
    to: "/settings",
    icon: Settings,
    detail: "Clearance period, remaining working days, and Philippine holidays.",
    available: true,
  },
];

const studentNav: NavItem[] = [
  {
    label: "Overview",
    to: "/dashboard",
    icon: LayoutDashboard,
    detail: "Here's your clearance progress.",
    available: true,
  },
  {
    label: "My Clearance",
    to: "/my-clearance",
    icon: ClipboardCheck,
    detail: "Your office results, hold reasons, and overall status.",
    available: true,
  },
  {
    label: "Clearance Slip",
    to: "/clearance-slip",
    icon: QrCode,
    detail: "Your signed QR slip. It appears only when every office has approved.",
    available: true,
  },
  {
    label: "Profile",
    to: "/profile",
    icon: UserRound,
    detail: "Your sign-in details.",
    available: true,
  },
];

function clearanceLabel(officeCode: string | undefined): string {
  if (officeCode === "LIBRARY") {
    return "Library Clearance";
  }
  if (officeCode === "ACCOUNTING") {
    return "Accounting Clearance";
  }
  if (officeCode === "STUDENT_AFFAIRS") {
    return "Student Affairs Clearance";
  }
  return "Office Clearance";
}

function staffNav(officeCode: string | undefined): NavItem[] {
  return [
    {
      label: "Overview",
      to: "/dashboard",
      icon: LayoutDashboard,
      detail: "Here's your office clearance overview.",
      available: true,
    },
    {
      label: "Student Records",
      to: "/student-records",
      icon: Users,
      detail: "Search the student masterlist for this office.",
      available: true,
    },
    {
      label: clearanceLabel(officeCode),
      to: "/office-clearance",
      icon: officeCode === "ACCOUNTING" ? Receipt : BookOpen,
      detail: "Approve this office or place a hold with a reason.",
      available: true,
    },
    {
      label: "Import Records",
      to: "/import-records",
      icon: FolderInput,
      detail: "Upload and inspect import files for your assigned office.",
      available: true,
    },
    {
      label: "Reports",
      to: "/reports",
      icon: BarChart3,
      detail: "Download this office's clearance report as CSV, JSON, or XML.",
      available: true,
    },
    {
      label: "Profile",
      to: "/profile",
      icon: UserRound,
      detail: "Your sign-in details.",
      available: true,
    },
  ];
}

export function navigationFor(user: AuthUser): NavItem[] {
  if (user.role === "ADMIN") {
    return adminNav;
  }
  if (user.role === "STAFF") {
    return staffNav(user.office?.office_code);
  }
  return studentNav;
}

export type NavSection = {
  label: string;
  items: NavItem[];
};

export function navigationSections(user: AuthUser): NavSection[] {
  const items = navigationFor(user).filter((item) => item.to !== "/profile");
  const pick = (...paths: string[]) => items.filter((item) => paths.includes(item.to));
  if (user.role === "ADMIN") {
    return [
      { label: "MAIN", items: pick("/dashboard") },
      {
        label: "MANAGEMENT",
        items: pick("/students", "/clearance", "/offices", "/users", "/imports", "/import-history", "/rejected"),
      },
      { label: "SYSTEM", items: pick("/reports", "/audit-logs", "/settings") },
    ];
  }
  if (user.role === "STAFF") {
    return [
      { label: "MAIN", items: pick("/dashboard") },
      { label: "MANAGEMENT", items: pick("/student-records", "/office-clearance", "/import-records", "/reports") },
    ];
  }
  return [
    { label: "MAIN", items: pick("/dashboard", "/my-clearance", "/clearance-slip") },
  ];
}
