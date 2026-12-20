import type { Metadata } from "next";
import { Workspace } from "@/components/layout/workspace";
import "./globals.css";
import "./workspace.css";
import "@/components/investigation/charts.css";

export const metadata: Metadata = { title: "TRACE — Data investigations", description: "Explore dataset profiles and saved evidence" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><Workspace>{children}</Workspace></body></html>;
}
