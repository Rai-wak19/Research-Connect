"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Bell,
  BookMarked,
  BookOpenCheck,
  Compass,
  FileSearch,
  FileText,
  FolderKanban,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Menu,
  Moon,
  Network,
  Search,
  Settings,
  Sparkles,
  Sun,
  Users,
  X,
} from "lucide-react";
import { apiRequest } from "@/lib/api";
import { cn, formatDate } from "@/lib/utils";
import type { NotificationList } from "@/types/api";
import { Button } from "@/components/ui/button";
import { useAuth } from "./auth-provider";
import { useTheme } from "./theme-provider";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/search", label: "Paper Search", icon: Search },
  { href: "/analyzer", label: "Paper Analyzer", icon: FileSearch },
  { href: "/research-gaps", label: "Gap Discovery", icon: Lightbulb },
  { href: "/recommendations", label: "Recommendations", icon: Sparkles },
  { href: "/knowledge-graph", label: "Knowledge Graph", icon: Network },
  { href: "/researchers", label: "Researchers", icon: Users },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/library", label: "Library & Notes", icon: BookMarked },
  { href: "/proposals", label: "Proposal Assistant", icon: FileText },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { profile, session, loading, signOut } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const queryClient = useQueryClient();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const { data: notifData } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiRequest<NotificationList>("/notifications"),
    enabled: Boolean(session),
    refetchInterval: 30_000,
  });

  const markReadMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/notifications/${id}/read`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const markAllMutation = useMutation({
    mutationFn: () => apiRequest("/notifications/read-all", { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });

  if (loading || !session) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3 text-sm text-muted-foreground">
          <Compass className="h-6 w-6 animate-spin text-primary" />
          <span>Loading your research workspace...</span>
        </div>
      </div>
    );
  }

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center gap-2.5 border-b px-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
          <BookOpenCheck className="h-4 w-4" />
        </div>
        <span className="font-semibold tracking-tight">ResearchConnect</span>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                active
                  ? "bg-accent text-accent-foreground"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t p-3">
        <div className="mb-2 rounded-lg bg-muted/60 px-3 py-2.5">
          <p className="truncate text-sm font-medium">{profile?.full_name || "Researcher"}</p>
          <p className="truncate text-xs text-muted-foreground">
            {profile?.academic_role || "Academic Member"}
          </p>
        </div>
        <Button
          variant="ghost"
          size="sm"
          className="w-full justify-start text-muted-foreground hover:text-destructive"
          onClick={signOut}
        >
          <LogOut className="h-4 w-4" />
          Sign Out
        </Button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r bg-card lg:block">{sidebarContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/40" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 bg-card shadow-xl">
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-md p-1 text-muted-foreground hover:bg-muted"
              aria-label="Close navigation"
            >
              <X className="h-5 w-5" />
            </button>
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b bg-background/90 px-4 backdrop-blur-sm sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-md p-2 text-muted-foreground hover:bg-muted lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Link href="/search" className="hidden sm:block">
              <Button variant="outline" size="sm" className="text-muted-foreground">
                <Search className="h-3.5 w-3.5" />
                <span>Search academic literature...</span>
              </Button>
            </Link>
          </div>

          <div className="flex items-center gap-2">
            <Button variant="ghost" size="icon" onClick={toggleTheme} aria-label="Toggle theme">
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>

            {/* Notification Bell */}
            <div className="relative">
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setNotifOpen((v) => !v)}
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {(notifData?.unread_count ?? 0) > 0 && (
                  <span className="absolute right-1.5 top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-primary px-1 text-[10px] font-bold text-primary-foreground">
                    {notifData!.unread_count}
                  </span>
                )}
              </Button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border bg-card p-3 shadow-lg sm:w-96">
                  <div className="mb-2 flex items-center justify-between border-b pb-2">
                    <span className="text-sm font-semibold">Notifications</span>
                    {(notifData?.unread_count ?? 0) > 0 && (
                      <button
                        onClick={() => markAllMutation.mutate()}
                        className="text-xs font-medium text-primary hover:underline"
                      >
                        Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-80 space-y-2 overflow-y-auto">
                    {!notifData?.items.length ? (
                      <p className="py-6 text-center text-xs text-muted-foreground">
                        No notifications yet.
                      </p>
                    ) : (
                      notifData.items.map((n) => (
                        <div
                          key={n.id}
                          className={cn(
                            "rounded-lg border p-2.5 text-xs",
                            !n.is_read ? "border-primary/30 bg-accent/40" : "bg-background"
                          )}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="font-semibold">{n.title}</p>
                            {!n.is_read && (
                              <button
                                onClick={() => markReadMutation.mutate(n.id)}
                                className="shrink-0 text-[11px] text-primary hover:underline"
                              >
                                Mark read
                              </button>
                            )}
                          </div>
                          <p className="mt-0.5 text-muted-foreground">{n.message}</p>
                          <div className="mt-1.5 flex items-center justify-between text-[11px] text-muted-foreground">
                            <span>{formatDate(n.created_at)}</span>
                            {n.link && (
                              <Link
                                href={n.link}
                                onClick={() => setNotifOpen(false)}
                                className="font-medium text-primary hover:underline"
                              >
                                View →
                              </Link>
                            )}
                          </div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}

