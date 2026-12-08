"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Lightbulb, Loader2, Sparkles } from "lucide-react";
import { apiRequest, ApiError } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Paper, ResearchGapRun } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export default function ResearchGapsPage() {
  const queryClient = useQueryClient();
  const [topic, setTopic] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [activeRun, setActiveRun] = useState<ResearchGapRun | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: savedPapers } = useQuery({
    queryKey: ["saved-papers"],
    queryFn: () => apiRequest<Paper[]>("/papers/saved"),
  });

  const { data: history } = useQuery({
    queryKey: ["gap-history"],
    queryFn: () => apiRequest<ResearchGapRun[]>("/research/gaps/history"),
  });

  const runMutation = useMutation({
    mutationFn: () =>
      apiRequest<ResearchGapRun>("/research/gaps", {
        method: "POST",
        body: JSON.stringify({
          topic: topic.trim(),
          paper_ids: selectedIds,
          max_papers: 12,
        }),
      }),
    onSuccess: (res) => {
      setErrorMsg(null);
      setActiveRun(res);
      queryClient.invalidateQueries({ queryKey: ["gap-history"] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.detail : "Gap discovery failed.");
    },
  });

  const displayed = activeRun || history?.[0] || null;

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
            Research Gap Discovery
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Synthesize themes, methodologies, and author-reported limitations to explore potential
            underexplored directions in retrieved literature.
          </p>
        </div>

        <Alert variant="warning" title="Scientific Verification Notice">
          AI-assisted gap discovery identifies <strong>potential underexplored directions</strong>{" "}
          within a retrieved sample of papers. It cannot prove that a topic has never been studied.
          Always inspect the cited supporting papers independently.
        </Alert>

        <Card>
          <CardHeader>
            <CardTitle>Explore a Research Topic</CardTitle>
            <CardDescription>
              Enter a topic and optionally include papers from your saved library.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {errorMsg && <Alert variant="error">{errorMsg}</Alert>}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (topic.trim().length >= 2) runMutation.mutate();
              }}
              className="flex flex-col gap-3 sm:flex-row"
            >
              <Input
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="e.g., Federated learning for low-resource clinical diagnostics"
              />
              <Button type="submit" disabled={runMutation.isPending || topic.trim().length < 2}>
                {runMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                Analyze Literature Sample
              </Button>
            </form>

            {savedPapers && savedPapers.length > 0 && (
              <div className="space-y-2">
                <Label className="text-xs text-muted-foreground">
                  Optional: Seed with saved papers ({selectedIds.length} selected)
                </Label>
                <div className="flex max-h-32 flex-wrap gap-2 overflow-y-auto rounded-lg border p-2.5">
                  {savedPapers.map((p) => {
                    const checked = selectedIds.includes(p.id);
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() =>
                          setSelectedIds((prev) =>
                            checked ? prev.filter((x) => x !== p.id) : [...prev, p.id]
                          )
                        }
                        className={`rounded-md border px-2.5 py-1 text-left text-xs transition-colors ${
                          checked
                            ? "border-primary bg-accent text-accent-foreground"
                            : "bg-background hover:bg-muted"
                        }`}
                      >
                        {p.title.slice(0, 65)}
                        {p.title.length > 65 ? "..." : ""}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {history && history.length > 1 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-muted-foreground">Recent runs:</span>
            {history.slice(0, 5).map((run) => (
              <Button
                key={run.id}
                size="sm"
                variant={displayed?.id === run.id ? "default" : "outline"}
                onClick={() => setActiveRun(run)}
              >
                {run.topic.slice(0, 32)}
              </Button>
            ))}
          </div>
        )}

        {!displayed ? (
          <EmptyState
            icon={Lightbulb}
            title="No gap analyses run yet"
            description="Enter a research topic above to retrieve papers and synthesize potential research directions."
          />
        ) : (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle>{displayed.topic}</CardTitle>
                  <Badge variant="outline">
                    {displayed.papers_analyzed_count} papers analyzed · {displayed.provider_used} ·{" "}
                    {formatDate(displayed.created_at)}
                  </Badge>
                </div>
                <CardDescription>{displayed.disclaimer}</CardDescription>
              </CardHeader>
              <CardContent className="grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-lg border p-3">
                  <h4 className="font-semibold">Recurring Themes</h4>
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                    {displayed.recurring_themes.map((t, i) => <li key={i}>{t}</li>)}
                  </ul>
                </div>
                <div className="rounded-lg border p-3">
                  <h4 className="font-semibold">Common Methodologies</h4>
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                    {displayed.common_methodologies.map((m, i) => <li key={i}>{m}</li>)}
                  </ul>
                </div>
                <div className="rounded-lg border p-3">
                  <h4 className="font-semibold">Studied Problems</h4>
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                    {displayed.frequently_studied_problems.map((p, i) => <li key={i}>{p}</li>)}
                  </ul>
                </div>
                <div className="rounded-lg border p-3">
                  <h4 className="font-semibold">Stated Limitations</h4>
                  <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                    {displayed.stated_limitations.map((l, i) => <li key={i}>{l}</li>)}
                  </ul>
                </div>
              </CardContent>
            </Card>

            <div className="space-y-4">
              <h2 className="font-serif text-xl font-semibold">
                Potential Underexplored Directions
              </h2>
              {displayed.potential_gaps.map((gap, idx) => (
                <Card key={idx}>
                  <CardHeader>
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <CardTitle className="text-lg">{gap.direction}</CardTitle>
                      <Badge variant="warning" className="uppercase">
                        <AlertTriangle className="mr-1 h-3 w-3" />
                        {gap.evidence_strength.replace(/_/g, " ")}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-3 text-sm">
                    <p className="text-muted-foreground">{gap.explanation}</p>
                    <div className="grid gap-3 md:grid-cols-2">
                      <div className="rounded-lg bg-muted/50 p-3">
                        <p className="text-xs font-semibold uppercase text-muted-foreground">
                          Suggested Research Question
                        </p>
                        <p className="mt-1 font-medium">{gap.suggested_research_question}</p>
                      </div>
                      <div className="rounded-lg bg-muted/50 p-3">
                        <p className="text-xs font-semibold uppercase text-muted-foreground">
                          Potential Methodology
                        </p>
                        <p className="mt-1">{gap.potential_methodology}</p>
                      </div>
                    </div>
                    <div>
                      <p className="text-xs font-semibold uppercase text-muted-foreground">
                        Evidence from Retrieved Literature
                      </p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {gap.evidence_from_literature}
                      </p>
                    </div>
                    {gap.supporting_papers.length > 0 && (
                      <div className="border-t pt-3">
                        <p className="mb-1.5 text-xs font-semibold uppercase text-muted-foreground">
                          Supporting Papers to Verify
                        </p>
                        <ul className="space-y-1 text-xs">
                          {gap.supporting_papers.map((sp) => (
                            <li key={sp.id}>
                              • <span className="font-medium">{sp.title}</span> (
                              {sp.year || "n.d."})
                              {sp.doi ? ` — DOI: ${sp.doi}` : ""}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

