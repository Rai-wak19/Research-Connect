"use client";

import React, { useState } from "react";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bookmark,
  BookmarkCheck,
  Copy,
  ExternalLink,
  FolderPlus,
  Loader2,
  Sparkles,
  StickyNote,
} from "lucide-react";
import { apiRequest, ApiError } from "@/lib/api";
import type {
  CitationExport,
  Paper,
  PaperAnalysis,
  PaperCollection,
  ResearchProject,
} from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

export default function PaperDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();

  const [fmt, setFmt] = useState<"apa" | "ieee" | "bibtex">("apa");
  const [selectedCollection, setSelectedCollection] = useState("");
  const [selectedProject, setSelectedProject] = useState("");
  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );
  const [analysis, setAnalysis] = useState<PaperAnalysis | null>(null);

  const { data: paper, isLoading } = useQuery({
    queryKey: ["paper", id],
    queryFn: () => apiRequest<Paper>(`/papers/${id}`),
  });

  const { data: citation } = useQuery({
    queryKey: ["paper-cite", id, fmt],
    queryFn: () => apiRequest<CitationExport>(`/papers/${id}/citation?fmt=${fmt}`),
    enabled: Boolean(id),
  });

  const { data: collections } = useQuery({
    queryKey: ["collections"],
    queryFn: () => apiRequest<PaperCollection[]>("/papers/collections"),
  });

  const { data: projects } = useQuery({
    queryKey: ["projects"],
    queryFn: () => apiRequest<ResearchProject[]>("/projects"),
  });

  const saveMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/papers/${id}/save`, { method: paper?.is_saved ? "DELETE" : "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["paper", id] }),
  });

  const analyzeMutation = useMutation({
    mutationFn: () =>
      apiRequest<PaperAnalysis>("/documents/analyze", {
        method: "POST",
        body: JSON.stringify({ paper_id: id }),
      }),
    onSuccess: (res) => setAnalysis(res),
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Analysis unavailable.",
      }),
  });

  const addCollectionMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/papers/collections/${selectedCollection}/papers/${id}`, { method: "POST" }),
    onSuccess: () =>
      setFeedback({ type: "success", text: "Paper added to selected collection." }),
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not add to collection.",
      }),
  });

  const addProjectMutation = useMutation({
    mutationFn: () =>
      apiRequest(`/projects/${selectedProject}/papers/${id}`, { method: "POST" }),
    onSuccess: () => setFeedback({ type: "success", text: "Paper attached to project." }),
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not attach paper to project.",
      }),
  });

  const createNoteMutation = useMutation({
    mutationFn: () =>
      apiRequest("/notes", {
        method: "POST",
        body: JSON.stringify({
          title: noteTitle.trim() || `Notes on ${paper?.title.slice(0, 60)}`,
          content: noteContent,
          paper_id: id,
        }),
      }),
    onSuccess: () => {
      setNoteTitle("");
      setNoteContent("");
      setFeedback({ type: "success", text: "Research note saved to your library." });
    },
    onError: (err) =>
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not save note.",
      }),
  });

  if (isLoading || !paper) {
    return (
      <AppShell>
        <div className="py-12 text-center text-sm text-muted-foreground">Loading paper details...</div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        {feedback && (
          <Alert variant={feedback.type === "error" ? "error" : "success"}>
            {feedback.text}
          </Alert>
        )}

        <Card>
          <CardContent className="p-6">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="secondary" className="uppercase">{paper.source}</Badge>
              {paper.publication_year && <Badge variant="outline">{paper.publication_year}</Badge>}
              {paper.is_open_access && <Badge variant="success">Open Access</Badge>}
              <span className="text-xs text-muted-foreground">{paper.citation_count} citations</span>
            </div>

            <h1 className="mt-3 font-serif text-2xl font-semibold leading-snug sm:text-3xl">
              {paper.title}
            </h1>

            <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted-foreground">
              {paper.authors.map((a, idx) => (
                <span key={idx}>
                  {a.author_name}
                  {a.institution ? ` (${a.institution})` : ""}
                </span>
              ))}
            </div>

            <div className="mt-2 text-xs text-muted-foreground">
              {paper.venue && <span>Published in {paper.venue} · </span>}
              {paper.doi && <span>DOI: {paper.doi}</span>}
            </div>

            <div className="mt-5 flex flex-wrap gap-2">
              <Button
                variant={paper.is_saved ? "secondary" : "default"}
                onClick={() => saveMutation.mutate()}
              >
                {paper.is_saved ? (
                  <>
                    <BookmarkCheck className="h-4 w-4" />
                    Saved in Library
                  </>
                ) : (
                  <>
                    <Bookmark className="h-4 w-4" />
                    Save Paper
                  </>
                )}
              </Button>

              <Button
                variant="outline"
                onClick={() => analyzeMutation.mutate()}
                disabled={analyzeMutation.isPending}
              >
                {analyzeMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Sparkles className="h-4 w-4" />
                )}
                Analyze Abstract with AI
              </Button>

              {(paper.open_access_url || paper.source_url) && (
                <a
                  href={paper.open_access_url || paper.source_url || "#"}
                  target="_blank"
                  rel="noreferrer"
                >
                  <Button variant="outline">
                    Open Publication
                    <ExternalLink className="h-4 w-4" />
                  </Button>
                </a>
              )}
            </div>

            <div className="mt-6 border-t pt-5">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
                Abstract
              </h2>
              <p className="mt-2 whitespace-pre-line text-sm leading-relaxed">
                {paper.abstract || "No abstract was provided by the metadata registry."}
              </p>
            </div>
          </CardContent>
        </Card>

        {analysis && (
          <Card>
            <CardHeader>
              <CardTitle>AI Abstract Analysis ({analysis.provider_used})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 text-sm">
              <div>
                <h4 className="font-semibold">Summary</h4>
                <p className="mt-1 text-muted-foreground">{analysis.short_summary}</p>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-lg border p-3">
                  <h4 className="font-semibold">Stated in Paper</h4>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                    {analysis.paper_stated_facts.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                </div>
                <div className="rounded-lg border p-3">
                  <h4 className="font-semibold">AI Interpretation</h4>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                    {analysis.ai_interpretations.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Citations & Organization */}
          <Card>
            <CardHeader>
              <CardTitle>Citation Export & Organization</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                {(["apa", "ieee", "bibtex"] as const).map((f) => (
                  <Button
                    key={f}
                    size="sm"
                    variant={fmt === f ? "default" : "outline"}
                    onClick={() => setFmt(f)}
                  >
                    {f.toUpperCase()}
                  </Button>
                ))}
              </div>
              {citation?.missing_fields && citation.missing_fields.length > 0 && (
                <Alert variant="warning">
                  Missing fields: {citation.missing_fields.join(", ")}. Verify manually.
                </Alert>
              )}
              <pre className="whitespace-pre-wrap rounded-lg border bg-muted p-3 text-xs">
                {citation?.citation || "Loading citation..."}
              </pre>
              <Button
                size="sm"
                variant="outline"
                onClick={() => citation && navigator.clipboard.writeText(citation.citation)}
              >
                <Copy className="h-3.5 w-3.5" />
                Copy
              </Button>

              <div className="grid gap-3 border-t pt-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <select
                    value={selectedCollection}
                    onChange={(e) => setSelectedCollection(e.target.value)}
                    className="flex h-9 w-full rounded-md border border-input bg-background px-2 text-xs"
                  >
                    <option value="">Select collection...</option>
                    {collections?.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full"
                    disabled={!selectedCollection}
                    onClick={() => addCollectionMutation.mutate()}
                  >
                    <FolderPlus className="h-3.5 w-3.5" />
                    Add to Collection
                  </Button>
                </div>

                <div className="space-y-1.5">
                  <select
                    value={selectedProject}
                    onChange={(e) => setSelectedProject(e.target.value)}
                    className="flex h-9 w-full rounded-md border border-input bg-background px-2 text-xs"
                  >
                    <option value="">Select project...</option>
                    {projects?.map((p) => (
                      <option key={p.id} value={p.id}>{p.title}</option>
                    ))}
                  </select>
                  <Button
                    size="sm"
                    variant="outline"
                    className="w-full"
                    disabled={!selectedProject}
                    onClick={() => addProjectMutation.mutate()}
                  >
                    <FolderPlus className="h-3.5 w-3.5" />
                    Attach to Project
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Add Note */}
          <Card>
            <CardHeader>
              <CardTitle>Add Research Note</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <Input
                placeholder="Note title..."
                value={noteTitle}
                onChange={(e) => setNoteTitle(e.target.value)}
              />
              <Textarea
                placeholder="Key findings, critique, methodology notes..."
                value={noteContent}
                onChange={(e) => setNoteContent(e.target.value)}
              />
              <Button
                disabled={!noteContent.trim() || createNoteMutation.isPending}
                onClick={() => createNoteMutation.mutate()}
              >
                <StickyNote className="h-4 w-4" />
                Save Note
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}

