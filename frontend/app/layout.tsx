import type { Metadata } from "next";
import { Sidebar } from "@/components/layout/sidebar";
import "./globals.css";

export const metadata: Metadata = { title: "TRACE — Data investigations", description: "Autonomous data investigation workspace" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body><div className="app-shell"><Sidebar/><main className="main"><div className="topbar"><span>Workspace / TRACE</span><span className="topbar-right"><span className="live-dot"/> Foundation release</span></div><div className="content">{children}</div></main></div></body></html>; }
