"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Database, FolderOpen, LayoutDashboard, ScanSearch, Settings, ChartNoAxesCombined } from "lucide-react";

const links = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/local", label: "Local folder", icon: FolderOpen },
  { href: "/datasets", label: "Datasets", icon: Database },
  { href: "/investigations", label: "Investigations", icon: ScanSearch },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  return <aside className="sidebar">
    <Link href="/dashboard" className="brand"><span className="brand-mark"><ChartNoAxesCombined size={21}/></span> TRACE</Link>
    <p className="side-label">WORKSPACE</p>
    <nav>{links.map(({href, label, icon: Icon}) =>
      <Link key={href} href={href} aria-current={pathname.startsWith(href) ? "page" : undefined}>
        <Icon size={16}/>{label}
      </Link>)}</nav>
    <div className="sidebar-foot">Investigation workspace<br/><span>Single user · v0.1</span></div>
  </aside>;
}
