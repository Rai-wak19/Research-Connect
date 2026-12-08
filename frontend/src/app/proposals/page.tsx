"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FileText, Loader2, Save, Sparkles, Trash2 } from "lucide-react";
import { z } from "zod";
import { proposalSchema } from "@/schemas/forms";
import { apiRequest, ApiError } from "@/lib/api";
import type { ProposalDraft } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

type ProposalForm = z.infer<typeof proposalSchema>;

export default function ProposalsPage() {
  const queryClient = useQueryClient();
  const [selectedDraft, setSelectedDraft] = useState<ProposalDraft | null>(null);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  const { data: drafts } = useQuery({
    queryKey: ["proposals"],
    queryFn: () => apiRequest<ProposalDraft[]>("/research/proposals"),
  });

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ProposalForm>({ resolver: zodResolver(proposalSchema) });

  const generateMutation = useMutation({
    mutationFn: ({ values, mode }: { values: ProposalForm; mode: "generate" | "manual" }) =>
      apiRequest<ProposalDraft>(`/research/proposals/${mode}`, {
        method: "POST",
        body: JSON.stringify(values),
      }),
    onSuccess: (draft) => {
      setFeedback(null);
      setSelectedDraft(draft);
      queryClient.invalidateQueries({ queryKey: ["proposals"] });
    },
    onError: (err) => {
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not create proposal draft.",
      });
    },
  });

  const saveDraftMutation = useMutation({
    mutationFn: (draft: ProposalDraft) =>
      apiRequest<ProposalDraft>(`/research/proposals/${draft.id}`, {
        method: "PUT",
        body: JSON.stringify({
          proposed_title: draft.proposed_title,
          background: draft.background,
          problem_statement: draft.problem_statement,
          objectives_section: draft.objectives_section,
          research_questions: draft.research_questions,
          methodology_section: draft.methodology_section,
          expected_contributions: draft.expected_contributions,
        }),
      }),
    onSuccess: (updated) => {
      setSelectedDraft(updated);
      setFeedback({ type: "success", text: "Proposal draft saved." });
      queryClient.invalidateQueries({ queryKey: ["proposals"] });
    },
  });

  const deleteDraftMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/research/proposals/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      setSelectedDraft(null);
      queryClient.invalidateQueries({ queryKey: ["proposals"] });
    },
  });

  const active = selectedDraft || drafts?.[0] || null;

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
            Research Proposal Assistant
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Structure academic research proposals grounded in retrieved literature. All generated
            drafts require independent human review.
          </p>
        </div>

        <Alert variant="warning" title="Academic Integrity Notice">
          Generated proposals are preliminary structural drafts requiring human scholarly review,
          citation checking, and institutional formatting.
        </Alert>

        {feedback && (
          <Alert variant={feedback.type === "error" ? "error" : "success"}>{feedback.text}</Alert>
        )}

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Builder Form + Drafts List */}
          <div className="space-y-6 lg:col-span-1">
            <Card>
              <CardHeader>
                <CardTitle>New Proposal Outline</CardTitle>
              </CardHeader>
              <CardContent>
                <form className="space-y-3">
                  <div className="space-y-1">
                    <Label>Research Topic *</Label>
                    <Input {...register("research_topic")} placeholder="e.g., Explainable AI in Triage" />
                    {errors.research_topic && (
                      <p className="text-xs text-destructive">{errors.research_topic.message}</p>
                    )}
                  </div>
                  <div className="space-y-1">
                    <Label>Research Field *</Label>
                    <Input {...register("research_field")} placeholder="e.g., Medical Informatics" />
                  </div>
                  <div className="space-y-1">
                    <Label>Research Problem *</Label>
                    <Textarea {...register("research_problem")} placeholder="Describe the core problem..." />
                  </div>
                  <div className="space-y-1">
                    <Label>Objectives *</Label>
                    <Textarea {...register("research_objectives")} placeholder="List main objectives..." />
                  </div>
                  <div className="space-y-1">
                    <Label>Preferred Methodology</Label>
                    <Input {...register("preferred_methodology")} placeholder="e.g., Mixed-methods, Randomized ablation" />
                  </div>
                  <div className="flex flex-col gap-2 pt-2">
                    <Button
                      type="button"
                      disabled={generateMutation.isPending}
                      onClick={handleSubmit((vals) =>
                        generateMutation.mutate({ values: vals, mode: "generate" })
                      )}
                    >
                      {generateMutation.isPending ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Sparkles className="h-4 w-4" />
                      )}
                      Generate AI Draft
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={generateMutation.isPending}
                      onClick={handleSubmit((vals) =>
                        generateMutation.mutate({ values: vals, mode: "manual" })
                      )}
                    >
                      Create Manual Template
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>

            {drafts && drafts.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>Saved Drafts</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {drafts.map((d) => (
                    <div
                      key={d.id}
                      onClick={() => setSelectedDraft(d)}
                      className={`flex cursor-pointer items-center justify-between rounded-lg border p-2.5 text-xs ${
                        active?.id === d.id ? "border-primary bg-accent/40" : "hover:bg-muted/50"
                      }`}
                    >
                      <span className="truncate font-medium">{d.proposed_title}</span>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteDraftMutation.mutate(d.id);
                        }}
                        className="ml-2 text-muted-foreground hover:text-destructive"
                        aria-label="Delete draft"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </CardContent>
              </Card>
            )}
          </div>

          {/* Editable Draft Editor */}
          <div className="lg:col-span-2">
            {!active ? (
              <EmptyState
                icon={FileText}
                title="No proposal draft selected"
                description="Generate an AI-assisted proposal draft or create a manual template on the left to start editing."
              />
            ) : (
              <Card>
                <CardHeader>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Badge variant="outline">
                      {active.is_ai_generated ? `AI Draft (${active.provider_used})` : "Manual Draft"}
                    </Badge>
                    <Button
                      size="sm"
                      onClick={() => saveDraftMutation.mutate(active)}
                      disabled={saveDraftMutation.isPending}
                    >
                      <Save className="h-3.5 w-3.5" />
                      Save Changes
                    </Button>
                  </div>
                  <CardDescription>{active.review_notice}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-1">
                    <Label>Proposed Title</Label>
                    <Input
                      value={active.proposed_title}
                      onChange={(e) =>
                        setSelectedDraft({ ...active, proposed_title: e.target.value })
                      }
                    />
                  </div>
                  <div className="space-y-1">
                    <Label>Background</Label>
                    <Textarea
                      rows={4}
                      value={active.background}
                      onChange={(e) => setSelectedDraft({ ...active, background: e.target.value })}
                    />
                  </div>
                  <div className="space-y-1">
                    <Label>Problem Statement</Label>
                    <Textarea
                      rows={3}
                      value={active.problem_statement}
                      onChange={(e) =>
                        setSelectedDraft({ ...active, problem_statement: e.target.value })
                      }
                    />
                  </div>
                  <div className="space-y-1">
                    <Label>Objectives</Label>
                    <Textarea
                      rows={3}
                      value={active.objectives_section}
                      onChange={(e) =>
                        setSelectedDraft({ ...active, objectives_section: e.target.value })
                      }
                    />
                  </div>
                  <div className="space-y-1">
                    <Label>Proposed Methodology</Label>
                    <Textarea
                      rows={4}
                      value={active.methodology_section}
                      onChange={(e) =>
                        setSelectedDraft({ ...active, methodology_section: e.target.value })
                      }
                    />
                  </div>
                  <div className="space-y-1">
                    <Label>Expected Contributions</Label>
                    <Textarea
                      rows={3}
                      value={active.expected_contributions}
                      onChange={(e) =>
                        setSelectedDraft({ ...active, expected_contributions: e.target.value })
                      }
                    />
                  </div>
                  {active.preliminary_references.length > 0 && (
                    <div className="border-t pt-3">
                      <Label>Grounded Preliminary References</Label>
                      <ul className="mt-2 space-y-1 text-xs text-muted-foreground">
                        {active.preliminary_references.map((ref, idx) => (
                          <li key={idx}>
                            [{idx + 1}] {ref.authors ? `${ref.authors} ` : ""}
                            ({ref.year || "n.d."}). <strong>{ref.title}</strong>
                            {ref.doi ? ` · DOI: ${ref.doi}` : ""}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}

