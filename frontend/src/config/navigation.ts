import {
  BarChart3,
  Bot,
  CheckCircle2,
  Code2,
  Compass,
  FileCheck2,
  FileText,
  Flame,
  FolderGit2,
  LayoutDashboard,
  Mic,
  Settings,
  Shield,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  path: string;
  icon: LucideIcon;
  group: "Core" | "Practice & Prep" | "Career & AI" | "Account";
  slug?: string;
  badge?: string;
  adminOnly?: boolean;
}

export const SIDEBAR_NAV_ITEMS: NavItem[] = [
  {
    label: "Dashboard",
    path: "/dashboard",
    icon: LayoutDashboard,
    group: "Core",
  },
  {
    label: "AI Career Mentor",
    path: "/mentor",
    icon: Bot,
    group: "Core",
    slug: "mentor",
    badge: "AI",
  },
  {
    label: "Coding Practice",
    path: "/coding",
    icon: Code2,
    group: "Practice & Prep",
    slug: "coding",
  },
  {
    label: "Daily Challenges",
    path: "/challenges",
    icon: Flame,
    group: "Practice & Prep",
    slug: "challenges",
  },
  {
    label: "Quizzes",
    path: "/quizzes",
    icon: CheckCircle2,
    group: "Practice & Prep",
    slug: "quizzes",
  },
  {
    label: "Skill Analysis",
    path: "/skills",
    icon: Compass,
    group: "Practice & Prep",
    slug: "skills",
  },
  {
    label: "Mock Interviews",
    path: "/interviews",
    icon: Mic,
    group: "Career & AI",
    slug: "interviews",
    badge: "AI",
  },
  {
    label: "Project Recommendations",
    path: "/projects",
    icon: FolderGit2,
    group: "Career & AI",
    slug: "projects",
  },
  {
    label: "Resume Builder",
    path: "/resume",
    icon: FileText,
    group: "Career & AI",
    slug: "resume",
  },
  {
    label: "ATS Analyzer",
    path: "/ats",
    icon: FileCheck2,
    group: "Career & AI",
    slug: "ats",
  },
  {
    label: "Performance Analytics",
    path: "/analytics",
    icon: BarChart3,
    group: "Account",
    slug: "analytics",
  },
  {
    label: "Profile and Settings",
    path: "/settings",
    icon: Settings,
    group: "Account",
  },
  {
    label: "Admin Dashboard",
    path: "/admin",
    icon: Shield,
    group: "Account",
    badge: "Admin",
    adminOnly: true,
  },
];
