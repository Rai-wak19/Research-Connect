"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  BookMarked,
  FileSearch,
  FolderKanban,
  Lightbulb,
  Network,
  PlusCircle,
  Search,
  Sparkles,
  Users,
} from "lucide-react";
import { apiRequest } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { DashboardOverview } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/ui/empty-state";
import { Alert } from "@/components/ui/alert";

const QUICK_ACTIONS = [
  { href: "/search", label: "Search Research Papers", icon: Search },
  { href: "/analyzer", label: "Analyze a Paper", icon: FileSearch },
  { href: "/knowledge-graph", label: "Discover Connections", icon: Network },
  { href: "/research-gaps", label: "Explore Research Topics", icon: Lightbulb },
  { href: "/researchers", label: "Find Collaborators", icon: Users },
  { href: "/projects", label: "Create Research Project", icon: PlusCircle },
];

export default function DashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => apiRequest<DashboardOverview>("/profiles/me/dashboard"),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
              Welcome back{data?.profile.full_name ? `, ${data.profile.full_name}` : ""}
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              {data?.profile.academic_role || "Academic Workspace"}
              {data?.profile.institution ? ` · ${data.profile.institution}` : ""}
            </p>
          </div>
          <Link href="/search">
            <Button>
              <Search className="h-4 w-4" />
              Search Literature
            </Button>
          </Link>
        </div>

        {error && (
          <Alert variant="error" title="Could not load dashboard">
            {(error as Error).message}
          </Alert>
        )}

        {/* Quick Actions */}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {QUICK_ACTIONS.map((qa) => {
            const Icon = qa.icon;
            return (
              <Link key={qa.href} href={qa.href}>
                <Card className="h-full cursor-pointer hover:border-primary/40 hover:bg-accent/30">
                  <CardContent className="flex flex-col items-start gap-2 p-4">
                    <div className="flex h-8 w-8 items-center justify-center rounded-md bg-accent text-accent-foreground">
                      <Icon className="h-4 w-4" />
                    </div>
                    <span className="text-xs font-semibold leading-snug">{qa.label}</span>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>

        {/* Real Metric Cards */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardHeader className="pb-1">
              <CardDescription>Saved Papers</CardDescription>
              <CardTitle className="text-2xl">{isLoading ? "—" : data?.counts.saved_papers ?? 0}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-1">
              <CardDescription>Active Research Projects</CardDescription>
              <CardTitle className="text-2xl">{isLoading ? "—" : data?.counts.active_projects ?? 0}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-1">
              <CardDescription>Pending Collaboration Requests</CardDescription>
              <CardTitle className="text-2xl">{isLoading ? "—" : data?.counts.pending_requests ?? 0}</CardTitle>
            </CardHeader>
          </Card>
          <Card>
            <CardHeader className="pb-1">
              <CardDescription>Recently Viewed Papers</CardDescription>
              <CardTitle className="text-2xl">{isLoading ? "—" : data?.counts.viewed_papers ?? 0}</CardTitle>
            </CardHeader>
          </Card>
        </div>

        {/* Activity Chart & Recent Activity */}
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Research Activity Overview (Last 7 Days)</CardTitle>
              <CardDescription>
                Logged actions across saved papers, analyses, projects, and collaboration.
              </CardDescription>
            </CardHeader>
            <CardContent className="h-64">
              {data?.activity_series?.length ? (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.activity_series}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="actions"
                      stroke="#4338ca"
                      fill="#4338ca"
                      fillOpacity={0.15}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              ) : (
                <EmptyState
                  icon={Sparkles}
                  title="No recorded activity yet"
                  description="Your paper saves, PDF analyses, and project actions will appear here."
                />
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Activity</CardTitle>
              <CardDescription>Latest recorded workspace events</CardDescription>
            </CardHeader>
            <CardContent>
              {!data?.recent_activities?.length ? (
                <p className="py-8 text-center text-sm text-muted-foreground">
                  No recent events recorded yet.
                </p>
              ) : (
                <ul className="space-y-3">
                  {data.recent_activities.slice(0, 6).map((act) => (
                    <li key={act.id} className="border-b pb-2.5 text-xs last:border-b-0">
                      <p className="font-medium leading-snug">{act.summary}</p>
                      <p className="mt-0.5 text-muted-foreground">{formatDate(act.created_at)}</p>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Recommended Papers & Suggested Researchers */}
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Recommended Research Papers</CardTitle>
                <CardDescription>Based on your research interests and reading history</CardDescription>
              </div>
              <Link href="/recommendations" className="text-xs font-medium text-primary hover:underline">
                View all
              </Link>
            </CardHeader>
            <CardContent>
              {!data?.recommended_papers?.length ? (
                <EmptyState
                  icon={Sparkles}
                  title="No recommendations yet"
                  description="Search or save papers matching your research interests to populate recommendations."
                  action={
                    <Link href="/search">
                      <Button size="sm" variant="outline">Search Papers</Button>
                    </Link>
                  }
                />
              ) : (
                <div className="space-y-3">
                  {data.recommended_papers.map((rec) => (
                    <div key={rec.paper.id} className="rounded-lg border p-3">
                      <Link
                        href={`/papers/${rec.paper.id}`}
                        className="text-sm font-semibold hover:text-primary"
                      >
                        {rec.paper.title}
                      </Link>
                      <p className="mt-1 text-xs text-muted-foreground">{rec.reason}</p>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Suggested Researchers</CardTitle>
                <CardDescription>Scholars with aligned research interests</CardDescription>
              </div>
              <Link href="/researchers" className="text-xs font-medium text-primary hover:underline">
                Explore directory
              </Link>
            </CardHeader>
            <CardContent>
              {!data?.suggested_researchers?.length ? (
                <EmptyState
                  icon={Users}
                  title="No researcher suggestions yet"
                  description="As discoverable researchers join with overlapping topics, they will appear here."
                />
              ) : (
                <div className="space-y-3">
                  {data.suggested_researchers.map((r) => (
                    <div key={r.id} className="flex items-start justify-between gap-3 rounded-lg border p-3">
                      <div>
                        <p className="text-sm font-semibold">{r.full_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {r.academic_role}
                          {r.institution ? ` · ${r.institution}` : ""}
                        </p>
                        {r.match_reason && (
                          <p className="mt-1 text-xs text-primary">{r.match_reason}</p>
                        )}
                      </div>
                      <Link href="/researchers">
                        <Button size="sm" variant="outline">Connect</Button>
                      </Link>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Recently Saved, Recently Viewed, Active Projects */}
        <div className="grid gap-6 lg:grid-cols-3">
          <Card>
            <CardHeader>
              <CardTitle>Recently Viewed</CardTitle>
            </CardHeader>
            <CardContent>
              {!data?.recently_viewed?.length ? (
                <p className="text-sm text-muted-foreground">No papers viewed yet.</p>
              ) : (
                <ul className="space-y-2.5">
                  {data.recently_viewed.map((p) => (
                    <li key={p.id} className="text-sm">
                      <Link href={`/papers/${p.id}`} className="font-medium hover:text-primary">
                        {p.title}
                      </Link>
                      <p className="text-xs text-muted-foreground">{p.publication_year || "n.d."}</p>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Recently Saved</CardTitle>
              <Link href="/library" className="text-xs text-primary hover:underline">
                Library
              </Link>
            </CardHeader>
            <CardContent>
              {!data?.recently_saved?.length ? (
                <EmptyState
                  icon={BookMarked}
                  title="No saved papers"
                  description="Save papers from Search to organize reading lists."
                />
              ) : (
                <ul className="space-y-2.5">
                  {data.recently_saved.map((p) => (
                    <li key={p.id} className="text-sm">
                      <Link href={`/papers/${p.id}`} className="font-medium hover:text-primary">
                        {p.title}
                      </Link>
                      <p className="text-xs text-muted-foreground">{p.venue || p.source}</p>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle>Active Projects</CardTitle>
              <Link href="/projects" className="text-xs text-primary hover:underline">
                All projects
              </Link>
            </CardHeader>
            <CardContent>
              {!data?.active_projects?.length ? (
                <EmptyState
                  icon={FolderKanban}
                  title="No active projects"
                  description="Create a project to organize tasks, notes, and collaborators."
                  action={
                    <Link href="/projects">
                      <Button size="sm" variant="outline">Create Project</Button>
                    </Link>
                  }
                />
              ) : (
                <div className="space-y-2.5">
                  {data.active_projects.map((proj) => (
                    <Link
                      key={proj.id}
                      href={`/projects/${proj.id}`}
                      className="block rounded-lg border p-3 hover:border-primary/40"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold">{proj.title}</span>
                        <Badge variant="outline">{proj.visibility}</Badge>
                      </div>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {proj.tasks_completed}/{proj.tasks_total} tasks completed · {proj.papers_count} papers
                      </p>
                    </Link>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Recent Collaboration Activity */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent Collaboration Activity</CardTitle>
              <CardDescription>Incoming and outgoing collaboration invitations</CardDescription>
            </div>
            <Link href="/researchers" className="text-xs font-medium text-primary hover:underline">
              Manage requests
            </Link>
          </CardHeader>
          <CardContent>
            {!data?.recent_collaboration?.length ? (
              <p className="text-sm text-muted-foreground">
                No collaboration requests yet. Discover researchers to start collaborating.
              </p>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2">
                {data.recent_collaboration.map((req) => (
                  <div key={req.id} className="rounded-lg border p-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">
                        {req.sender_name} → {req.receiver_name}
                      </span>
                      <Badge variant="outline" className="capitalize">
                        {req.status}
                      </Badge>
                    </div>
                    {req.message && (
                      <p className="mt-1 line-clamp-2 text-muted-foreground">{req.message}</p>
                    )}
                    <p className="mt-1 text-muted-foreground">{formatDate(req.updated_at)}</p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}

