"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { MessageSquare, Plus, Send, UserPlus } from "lucide-react";
import { apiRequest, ApiError } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { ProjectDetail, ProjectTask, PublicProfile } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();

  const [taskTitle, setTaskTitle] = useState("");
  const [taskAssignee, setTaskAssignee] = useState("");
  const [taskDue, setTaskDue] = useState("");
  const [isMilestone, setIsMilestone] = useState(false);

  const [inviteUserId, setInviteUserId] = useState("");
  const [inviteRole, setInviteRole] = useState<"member" | "admin">("member");
  const [commentText, setCommentText] = useState("");
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  const { data: project, isLoading, error } = useQuery({
    queryKey: ["project", id],
    queryFn: () => apiRequest<ProjectDetail>(`/projects/${id}`),
  });

  const { data: connections } = useQuery({
    queryKey: ["collab-connections"],
    queryFn: () => apiRequest<PublicProfile[]>("/collaborators/connections"),
  });

  const updateProjectStatusMutation = useMutation({
    mutationFn: (status: "active" | "completed" | "archived") =>
      apiRequest(`/projects/${id}`, {
        method: "PUT",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      setFeedback({ type: "success", text: "Project status updated." });
      queryClient.invalidateQueries({ queryKey: ["project", id] });
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not update project.",
      }),
  });

  const createTaskMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/projects/${id}/tasks`, {
        method: "POST",
        body: JSON.stringify({
          title: taskTitle.trim(),
          assigned_to: taskAssignee || null,
          due_date: taskDue || null,
          is_milestone: isMilestone,
        }),
      }),
    onSuccess: () => {
      setTaskTitle("");
      setTaskDue("");
      setIsMilestone(false);
      queryClient.invalidateQueries({ queryKey: ["project", id] });
    },
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not create task.",
      }),
  });

  const updateTaskMutation = useMutation({
    mutationFn: ({ taskId, status }: { taskId: string; status: ProjectTask["status"] }) =>
      apiRequest(`/projects/${id}/tasks/${taskId}`, {
        method: "PUT",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["project", id] }),
  });

  const inviteMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/projects/${id}/members`, {
        method: "POST",
        body: JSON.stringify({ user_id: inviteUserId, role: inviteRole }),
      }),
    onSuccess: () => {
      setInviteUserId("");
      setFeedback({ type: "success", text: "Collaborator added to project." });
      queryClient.invalidateQueries({ queryKey: ["project", id] });
    },
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not invite collaborator.",
      }),
  });

  const commentMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/projects/${id}/comments`, {
        method: "POST",
        body: JSON.stringify({ content: commentText.trim() }),
      }),
    onSuccess: () => {
      setCommentText("");
      queryClient.invalidateQueries({ queryKey: ["project", id] });
    },
  });

  if (isLoading) {
    return (
      <AppShell>
        <p className="py-12 text-center text-sm text-muted-foreground">Loading project...</p>
      </AppShell>
    );
  }

  if (error || !project) {
    return (
      <AppShell>
        <Alert variant="error" title="Project inaccessible">
          {(error as Error)?.message || "Unable to open this project."}
        </Alert>
      </AppShell>
    );
  }

  const taskChartData = [
    { name: "To Do", count: project.tasks.filter((t) => t.status === "todo").length },
    { name: "In Progress", count: project.tasks.filter((t) => t.status === "in_progress").length },
    { name: "Completed", count: project.tasks.filter((t) => t.status === "completed").length },
  ];

  const isAdminOrOwner = project.my_role === "owner" || project.my_role === "admin";
  const existingMemberIds = new Set(project.members.map((m) => m.user_id));
  const invitableConnections = (connections || []).filter((c) => !existingMemberIds.has(c.id));

  return (
    <AppShell>
      <div className="space-y-6">
        {feedback && (
          <Alert variant={feedback.type === "error" ? "error" : "success"}>{feedback.text}</Alert>
        )}

        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="outline" className="capitalize">{project.visibility}</Badge>
                <Badge variant="secondary" className="capitalize">{project.status}</Badge>
                {project.my_role && <Badge>Role: {project.my_role}</Badge>}
              </div>
              {isAdminOrOwner && (
                <select
                  aria-label="Project status"
                  value={project.status}
                  onChange={(e) =>
                    updateProjectStatusMutation.mutate(
                      e.target.value as "active" | "completed" | "archived"
                    )
                  }
                  className="flex h-8 rounded-md border border-input bg-background px-2 text-xs"
                >
                  <option value="active">Active</option>
                  <option value="completed">Completed</option>
                  <option value="archived">Archived</option>
                </select>
              )}
            </div>
            <CardTitle className="pt-2 font-serif text-2xl sm:text-3xl">{project.title}</CardTitle>
            <CardDescription>{project.research_topic}</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 text-sm md:grid-cols-2">
            <div>
              <h4 className="font-semibold">Description</h4>
              <p className="mt-1 text-muted-foreground">
                {project.description || "No project description provided."}
              </p>
            </div>
            <div>
              <h4 className="font-semibold">Objectives</h4>
              <p className="mt-1 text-muted-foreground">
                {project.objectives || "No specific objectives recorded yet."}
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Analytics & Members */}
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Task Progress Analytics</CardTitle>
            </CardHeader>
            <CardContent className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={taskChartData}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#4338ca" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Project Members ({project.members.length})</CardTitle>
              <CardDescription>
                Only accepted collaborators can be invited to private projects
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <ul className="space-y-2 text-sm">
                {project.members.map((m) => (
                  <li key={m.id} className="flex items-center justify-between rounded border px-3 py-2">
                    <div>
                      <p className="font-medium">{m.full_name}</p>
                      <p className="text-xs text-muted-foreground">
                        {m.academic_role}
                        {m.institution ? ` · ${m.institution}` : ""}
                      </p>
                    </div>
                    <Badge variant="outline" className="capitalize">{m.role}</Badge>
                  </li>
                ))}
              </ul>

              {isAdminOrOwner && (
                <div className="flex flex-wrap gap-2 border-t pt-3">
                  <select
                    value={inviteUserId}
                    onChange={(e) => setInviteUserId(e.target.value)}
                    className="flex h-9 flex-1 rounded-md border border-input bg-background px-2 text-xs"
                  >
                    <option value="">Select accepted collaborator...</option>
                    {invitableConnections.map((c) => (
                      <option key={c.id} value={c.id}>{c.full_name}</option>
                    ))}
                  </select>
                  <select
                    value={inviteRole}
                    onChange={(e) => setInviteRole(e.target.value as "member" | "admin")}
                    className="flex h-9 rounded-md border border-input bg-background px-2 text-xs"
                  >
                    <option value="member">Member</option>
                    <option value="admin">Admin</option>
                  </select>
                  <Button
                    size="sm"
                    disabled={!inviteUserId}
                    onClick={() => inviteMutation.mutate()}
                  >
                    <UserPlus className="h-3.5 w-3.5" />
                    Invite
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Tasks & Milestones */}
        <Card>
          <CardHeader>
            <CardTitle>Tasks &amp; Milestones</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (taskTitle.trim()) createTaskMutation.mutate();
              }}
              className="grid gap-2 sm:grid-cols-5"
            >
              <Input
                value={taskTitle}
                onChange={(e) => setTaskTitle(e.target.value)}
                placeholder="New task or milestone..."
                className="sm:col-span-2"
              />
              <select
                value={taskAssignee}
                onChange={(e) => setTaskAssignee(e.target.value)}
                className="flex h-9 rounded-md border border-input bg-background px-2 text-xs"
              >
                <option value="">Unassigned</option>
                {project.members.map((m) => (
                  <option key={m.user_id} value={m.user_id}>{m.full_name}</option>
                ))}
              </select>
              <Input type="date" value={taskDue} onChange={(e) => setTaskDue(e.target.value)} />
              <div className="flex items-center gap-2">
                <label className="flex items-center gap-1 text-xs">
                  <input
                    type="checkbox"
                    checked={isMilestone}
                    onChange={(e) => setIsMilestone(e.target.checked)}
                  />
                  Milestone
                </label>
                <Button type="submit" size="sm" className="ml-auto">
                  <Plus className="h-3.5 w-3.5" />
                  Add
                </Button>
              </div>
            </form>

            {!project.tasks.length ? (
              <p className="text-sm text-muted-foreground">No tasks created yet.</p>
            ) : (
              <div className="space-y-2">
                {project.tasks.map((t) => (
                  <div
                    key={t.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3 text-sm"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium">{t.title}</span>
                        {t.is_milestone && <Badge variant="default">Milestone</Badge>}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {t.assignee_name ? `Assigned to ${t.assignee_name}` : "Unassigned"}
                        {t.due_date ? ` · Due ${t.due_date}` : ""}
                      </p>
                    </div>
                    <select
                      value={t.status}
                      onChange={(e) =>
                        updateTaskMutation.mutate({
                          taskId: t.id,
                          status: e.target.value as ProjectTask["status"],
                        })
                      }
                      className="flex h-8 rounded-md border border-input bg-background px-2 text-xs"
                    >
                      <option value="todo">To Do</option>
                      <option value="in_progress">In Progress</option>
                      <option value="completed">Completed</option>
                    </select>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Associated Papers & Comments */}
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Associated Papers ({project.papers.length})</CardTitle>
            </CardHeader>
            <CardContent>
              {!project.papers.length ? (
                <p className="text-sm text-muted-foreground">
                  No papers attached yet. Open any paper&apos;s detail page to attach it here.
                </p>
              ) : (
                <ul className="space-y-2.5 text-sm">
                  {project.papers.map((p) => (
                    <li key={p.id} className="rounded border p-2.5">
                      <Link href={`/papers/${p.id}`} className="font-medium hover:text-primary">
                        {p.title}
                      </Link>
                      <p className="text-xs text-muted-foreground">
                        {p.publication_year || "n.d."} · {p.venue || p.source}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <MessageSquare className="h-4 w-4 text-primary" />
                Project Discussion
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="max-h-64 space-y-2.5 overflow-y-auto">
                {!project.comments.length ? (
                  <p className="text-sm text-muted-foreground">No comments yet.</p>
                ) : (
                  project.comments.map((c) => (
                    <div key={c.id} className="rounded-lg border p-3 text-xs">
                      <div className="flex justify-between font-semibold">
                        <span>{c.author_name}</span>
                        <span className="font-normal text-muted-foreground">
                          {formatDate(c.created_at)}
                        </span>
                      </div>
                      <p className="mt-1 text-sm text-muted-foreground">{c.content}</p>
                    </div>
                  ))
                )}
              </div>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (commentText.trim()) commentMutation.mutate();
                }}
                className="flex gap-2"
              >
                <Input
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  placeholder="Share an update with project members..."
                />
                <Button type="submit" size="sm">
                  <Send className="h-3.5 w-3.5" />
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}

