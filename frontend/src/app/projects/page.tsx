"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FolderKanban, Loader2, Plus, X } from "lucide-react";
import { z } from "zod";
import { projectCreateSchema } from "@/schemas/forms";
import { apiRequest, ApiError } from "@/lib/api";
import type { ResearchProject } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

type CreateProjectForm = z.infer<typeof projectCreateSchema>;

export default function ProjectsPage() {
  const queryClient = useQueryClient();
  const [modalOpen, setModalOpen] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: projects, isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiRequest<ResearchProject[]>("/projects"),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreateProjectForm>({
    resolver: zodResolver(projectCreateSchema),
    defaultValues: { visibility: "private" },
  });

  const createMutation = useMutation({
    mutationFn: (values: CreateProjectForm) =>
      apiRequest<ResearchProject>("/projects", {
        method: "POST",
        body: JSON.stringify({
          ...values,
          start_date: values.start_date || null,
          expected_completion_date: values.expected_completion_date || null,
        }),
      }),
    onSuccess: () => {
      setModalOpen(false);
      setErrorMsg(null);
      reset();
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.detail : "Could not create project.");
    },
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
              Research Projects
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Coordinate papers, milestones, tasks, and collaborator permissions in one workspace.
            </p>
          </div>
          <Button onClick={() => setModalOpen(true)}>
            <Plus className="h-4 w-4" />
            New Research Project
          </Button>
        </div>

        {isLoading ? (
          <p className="text-sm text-muted-foreground">Loading projects...</p>
        ) : !projects?.length ? (
          <EmptyState
            icon={FolderKanban}
            title="No research projects yet"
            description="Create a project to track milestones, assign tasks to accepted collaborators, and organize literature."
            action={
              <Button onClick={() => setModalOpen(true)}>
                <Plus className="h-4 w-4" />
                Create First Project
              </Button>
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => {
              const pct =
                p.tasks_total > 0 ? Math.round((p.tasks_completed / p.tasks_total) * 100) : 0;
              return (
                <Link key={p.id} href={`/projects/${p.id}`}>
                  <Card className="h-full cursor-pointer hover:border-primary/40 hover:shadow-md">
                    <CardHeader>
                      <div className="flex items-center justify-between gap-2">
                        <Badge variant="outline" className="capitalize">{p.visibility}</Badge>
                        <Badge variant="secondary" className="capitalize">{p.status}</Badge>
                      </div>
                      <CardTitle className="pt-2">{p.title}</CardTitle>
                      <CardDescription>{p.research_topic}</CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs text-muted-foreground">
                      {p.description && <p className="line-clamp-2">{p.description}</p>}
                      <div>
                        <div className="mb-1 flex justify-between">
                          <span>Task Progress</span>
                          <span>
                            {p.tasks_completed}/{p.tasks_total} ({pct}%)
                          </span>
                        </div>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
                          <div
                            className="h-full bg-primary transition-all"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                      <div className="flex justify-between pt-1">
                        <span>{p.members_count} members</span>
                        <span>{p.papers_count} papers</span>
                      </div>
                    </CardContent>
                  </Card>
                </Link>
              );
            })}
          </div>
        )}

        {modalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <Card className="max-h-[90vh] w-full max-w-lg overflow-y-auto">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Create Research Project</CardTitle>
                <button onClick={() => setModalOpen(false)} aria-label="Close">
                  <X className="h-4 w-4" />
                </button>
              </CardHeader>
              <CardContent>
                {errorMsg && <Alert variant="error" className="mb-4">{errorMsg}</Alert>}
                <form
                  onSubmit={handleSubmit((vals) => createMutation.mutate(vals))}
                  className="space-y-4"
                >
                  <div className="space-y-1">
                    <Label>Project Title *</Label>
                    <Input {...register("title")} placeholder="e.g., Clinical NLP Evaluation Study" />
                    {errors.title && (
                      <p className="text-xs text-destructive">{errors.title.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label>Research Topic *</Label>
                    <Input {...register("research_topic")} placeholder="e.g., Biomedical NLP" />
                    {errors.research_topic && (
                      <p className="text-xs text-destructive">{errors.research_topic.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label>Description</Label>
                    <Textarea {...register("description")} placeholder="Scope and context..." />
                  </div>
                  <div className="space-y-1">
                    <Label>Objectives</Label>
                    <Textarea {...register("objectives")} placeholder="Key research objectives..." />
                  </div>
                  <div className="grid gap-3 sm:grid-cols-3">
                    <div className="space-y-1">
                      <Label>Visibility</Label>
                      <select
                        {...register("visibility")}
                        className="flex h-9 w-full rounded-md border border-input bg-background px-2 text-sm"
                      >
                        <option value="private">Private</option>
                        <option value="collaborators">Collaborators</option>
                        <option value="public">Public</option>
                      </select>
                    </div>
                    <div className="space-y-1">
                      <Label>Start Date</Label>
                      <Input type="date" {...register("start_date")} />
                    </div>
                    <div className="space-y-1">
                      <Label>Target Date</Label>
                      <Input type="date" {...register("expected_completion_date")} />
                    </div>
                  </div>
                  <Button type="submit" className="w-full" disabled={createMutation.isPending}>
                    {createMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
                    Create Project
                  </Button>
                </form>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </AppShell>
  );
}

