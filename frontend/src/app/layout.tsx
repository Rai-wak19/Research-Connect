import type { Metadata } from "next";
import "@/styles/globals.css";
import { ThemeProvider } from "@/components/layout/theme-provider";
import { QueryProvider } from "@/components/layout/query-provider";
import { AuthProvider } from "@/components/layout/auth-provider";

export const metadata: Metadata = {
  title: "ResearchConnect AI — Intelligent Research Discovery & Academic Collaboration",
  description:
    "Discover academic literature, analyze research PDFs with grounded citations, explore potential research gaps, and collaborate on structured research projects.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body suppressHydrationWarning className="min-h-screen font-sans">
        <ThemeProvider>
          <QueryProvider>
            <AuthProvider>{children}</AuthProvider>
          </QueryProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}