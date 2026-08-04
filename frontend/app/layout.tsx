import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "Agent Trendly", description: "Agentic customer assistant for Trendly." };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
