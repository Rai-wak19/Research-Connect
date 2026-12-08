"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  FileSearch,
  FileUp,
  Loader2,
  MessageSquare,
  Send,
  Sparkles,
  Trash2,
} from "lucide-react";
import { apiRequest, ApiError } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/utils";
import type { DocumentQuestion, PaperAnalysis, UploadedDocument } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export default function AnalyzerPage() {
  const queryClient = useQueryClient();
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: documents, isLoading } = useQuery({
    queryKey: ["documents"],
    queryFn: () => apiRequest<UploadedDocument[]>("/documents"),
  });

  const activeDoc = documents?.find((d) => d.id === selectedDocId) || documents?.[0] || null;

  const { data: analyses } = useQuery({
    queryKey: ["doc-analyses", activeDoc?.id],
    queryFn: () => apiRequest<PaperAnalysis[]>(`/documents/${activeDoc!.id}/analyses`),
    enabled: Boolean(activeDoc && activeDoc.extraction_status === "extracted"),
  });

  const { data: questions } = useQuery({
    queryKey: ["doc-questions", activeDoc?.id],
    queryFn: () => apiRequest<DocumentQuestion[]>(`/documents/${activeDoc!.id}/questions`),
    enabled: Boolean(activeDoc && activeDoc.extraction_status === "extracted"),
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return apiRequest<UploadedDocument>("/documents/upload", {
        method: "POST",
        body: form,
      });
    },
    onSuccess: (doc) => {
      setErrorMsg(null);
      setSelectedDocId(doc.id);
      queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.detail : "PDF upload failed.");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (docId: string) => apiRequest(`/documents/${docId}`, { method: "DELETE" }),
    onSuccess: () => {
      setSelectedDocId(null);
      queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
  });

  const analyzeMutation = useMutation({
    mutationFn: (docId: string) =>
      apiRequest<PaperAnalysis>("/documents/analyze", {
        method: "POST",
        body: JSON.stringify({ document_id: docId }),
      }),
    onSuccess: () => {
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ["doc-analyses", activeDoc?.id] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.detail : "AI analysis unavailable.");
    },
  });

  const askMutation = useMutation({
    mutationFn: ({ docId, q }: { docId: string; q: string }) =>
      apiRequest<DocumentQuestion>(`/documents/${docId}/ask`, {
        method: "POST",
        body: JSON.stringify({ question: q }),
      }),
    onSuccess: () => {
      setQuestion("");
      setErrorMsg(null);
      queryClient.invalidateQueries({ queryKey: ["doc-questions", activeDoc?.id] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.detail : "Question answering unavailable.");
    },
  });

  const latestAnalysis = analyses?.[0] || null;

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
              AI Research Paper Analyzer
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Upload PDFs you have permission to use for text extraction, structured analysis, and
              citation-grounded Q&amp;A.
            </p>
          </div>
          <label className="cursor-pointer">
            <input
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                if (!file) return;
                if (!file.name.toLowerCase().endsWith(".pdf")) {
                  setErrorMsg("Only PDF files (.pdf) are supported.");
                  return;
                }
                if (file.size > 15 * 1024 * 1024) {
                  setErrorMsg("File exceeds the 15 MB upload limit.");
                  return;
                }
                uploadMutation.mutate(file);
              }}
            />
            <span className="inline-flex h-9 items-center gap-2 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground shadow-sm hover:bg-primary/90">
              {uploadMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <FileUp className="h-4 w-4" />
              )}
              Upload Permitted PDF
            </span>
          </label>
        </div>

        {errorMsg && (
          <Alert variant="error" title="Operation notice">
            {errorMsg}
          </Alert>
        )}

        <div className="grid gap-6 lg:grid-cols-3">
          {/* Document List */}
          <Card className="lg:col-span-1">
            <CardHeader>
              <CardTitle>Your Uploaded PDFs</CardTitle>
              <CardDescription>Private to your account by default</CardDescription>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <p className="text-sm text-muted-foreground">Loading documents...</p>
              ) : !documents?.length ? (
                <EmptyState
                  icon={FileSearch}
                  title="No PDFs uploaded"
                  description="Upload a research paper PDF (up to 15 MB) to extract text and run RAG Q&A."
                />
              ) : (
                <div className="space-y-2.5">
                  {documents.map((doc) => (
                    <div
                      key={doc.id}
                      onClick={() => setSelectedDocId(doc.id)}
                      className={`cursor-pointer rounded-lg border p-3 transition-colors ${
                        activeDoc?.id === doc.id
                          ? "border-primary bg-accent/40"
                          : "hover:bg-muted/50"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="line-clamp-2 text-sm font-semibold">{doc.title}</p>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            deleteMutation.mutate(doc.id);
                          }}
                          className="text-muted-foreground hover:text-destructive"
                          aria-label="Delete document"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px]">
                        <Badge
                          variant={
                            doc.extraction_status === "extracted"
                              ? "success"
                              : doc.extraction_status === "needs_ocr"
                              ? "warning"
                              : "destructive"
                          }
                        >
                          {doc.extraction_status.replace("_", " ")}
                        </Badge>
                        <span className="text-muted-foreground">
                          {doc.page_count}p · {formatBytes(doc.file_size_bytes)}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-muted-foreground">
                        {formatDate(doc.created_at)}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Active Document Workspace */}
          <div className="space-y-6 lg:col-span-2">
            {!activeDoc ? (
              <EmptyState
                icon={FileSearch}
                title="Select or upload a paper"
                description="Choose an uploaded PDF on the left to view extracted structure, run AI analysis, or ask grounded questions."
              />
            ) : (
              <>
                <Card>
                  <CardHeader className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                    <div>
                      <CardTitle>{activeDoc.title}</CardTitle>
                      <CardDescription>
                        {activeDoc.filename} · {activeDoc.page_count} pages ·{" "}
                        {activeDoc.chunk_count} indexed chunks
                      </CardDescription>
                    </div>
                    {activeDoc.extraction_status === "extracted" && (
                      <Button
                        onClick={() => analyzeMutation.mutate(activeDoc.id)}
                        disabled={analyzeMutation.isPending}
                      >
                        {analyzeMutation.isPending ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Sparkles className="h-4 w-4" />
                        )}
                        {latestAnalysis ? "Re-run AI Analysis" : "Analyze Paper"}
                      </Button>
                    )}
                  </CardHeader>
                  <CardContent>
                    {activeDoc.extraction_status !== "extracted" ? (
                      <Alert variant="warning" title="Text extraction limitation">
                        {activeDoc.extraction_message ||
                          "Text could not be extracted from this PDF."}
                      </Alert>
                    ) : latestAnalysis ? (
                      <div className="space-y-5 text-sm">
                        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                          <Badge variant="outline">
                            Provider: {latestAnalysis.provider_used} ({latestAnalysis.model_used})
                          </Badge>
                          <span>{formatDate(latestAnalysis.created_at)}</span>
                        </div>

                        <div>
                          <h4 className="font-semibold">Short Summary</h4>
                          <p className="mt-1 text-muted-foreground">{latestAnalysis.short_summary}</p>
                        </div>

                        <div>
                          <h4 className="font-semibold">Detailed Summary</h4>
                          <p className="mt-1 whitespace-pre-line text-muted-foreground">
                            {latestAnalysis.detailed_summary}
                          </p>
                        </div>

                        <div className="grid gap-4 sm:grid-cols-2">
                          <div className="rounded-lg border p-3.5">
                            <h4 className="font-semibold">Research Problem</h4>
                            <p className="mt-1 text-xs text-muted-foreground">
                              {latestAnalysis.research_problem}
                            </p>
                          </div>
                          <div className="rounded-lg border p-3.5">
                            <h4 className="font-semibold">Methodology & Datasets</h4>
                            <p className="mt-1 text-xs text-muted-foreground">
                              {latestAnalysis.methodology}
                            </p>
                            {latestAnalysis.dataset_info && (
                              <p className="mt-1.5 text-xs">
                                <strong>Datasets:</strong> {latestAnalysis.dataset_info}
                              </p>
                            )}
                          </div>
                        </div>

                        <div className="grid gap-4 sm:grid-cols-2">
                          <div>
                            <h4 className="font-semibold">Main Findings</h4>
                            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                              {latestAnalysis.main_findings.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                          <div>
                            <h4 className="font-semibold">Contributions</h4>
                            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                              {latestAnalysis.contributions.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                          <div>
                            <h4 className="font-semibold">Limitations</h4>
                            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                              {latestAnalysis.limitations.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                          <div>
                            <h4 className="font-semibold">Future Directions</h4>
                            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-muted-foreground">
                              {latestAnalysis.future_directions.map((item, i) => (
                                <li key={i}>{item}</li>
                              ))}
                            </ul>
                          </div>
                        </div>

                        {/* Crucial distinction: Paper-Stated vs AI Interpretation */}
                        <div className="grid gap-4 border-t pt-4 sm:grid-cols-2">
                          <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-3.5 dark:border-emerald-900 dark:bg-emerald-950/20">
                            <h4 className="font-semibold text-emerald-900 dark:text-emerald-300">
                              Explicitly Stated in Paper
                            </h4>
                            <ul className="mt-2 list-disc space-y-1 pl-4 text-xs">
                              {latestAnalysis.paper_stated_facts.map((f, i) => (
                                <li key={i}>{f}</li>
                              ))}
                            </ul>
                          </div>
                          <div className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-3.5 dark:border-indigo-900 dark:bg-indigo-950/20">
                            <h4 className="font-semibold text-indigo-900 dark:text-indigo-300">
                              AI Interpretation & Synthesis
                            </h4>
                            <ul className="mt-2 list-disc space-y-1 pl-4 text-xs">
                              {latestAnalysis.ai_interpretations.map((f, i) => (
                                <li key={i}>{f}</li>
                              ))}
                            </ul>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <p className="text-sm text-muted-foreground">
                        PDF text is extracted and indexed into {activeDoc.chunk_count} passages.
                        Click &ldquo;Analyze Paper&rdquo; (requires configured LLM provider) or ask
                        questions below.
                      </p>
                    )}
                  </CardContent>
                </Card>

                {/* RAG Q&A */}
                {activeDoc.extraction_status === "extracted" && (
                  <Card>
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <MessageSquare className="h-4 w-4 text-primary" />
                        Ask Questions About This Paper (RAG)
                      </CardTitle>
                      <CardDescription>
                        Answers are grounded in retrieved document chunks and include page &amp;
                        section references.
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          if (question.trim().length >= 3) {
                            askMutation.mutate({ docId: activeDoc.id, q: question.trim() });
                          }
                        }}
                        className="flex gap-2"
                      >
                        <Input
                          value={question}
                          onChange={(e) => setQuestion(e.target.value)}
                          placeholder="e.g., What methodology does this paper use and what limitations are reported?"
                        />
                        <Button type="submit" disabled={askMutation.isPending}>
                          {askMutation.isPending ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            <Send className="h-4 w-4" />
                          )}
                          Ask
                        </Button>
                      </form>

                      <div className="space-y-4">
                        {questions?.map((qa) => (
                          <div key={qa.id} className="rounded-xl border bg-background p-4 text-sm">
                            <p className="font-semibold">Q: {qa.question}</p>
                            <p className="mt-2 whitespace-pre-line leading-relaxed text-muted-foreground">
                              {qa.answer}
                            </p>
                            {qa.citations.length > 0 && (
                              <div className="mt-3 space-y-2 border-t pt-3">
                                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                                  Supporting Paper Passages
                                </p>
                                {qa.citations.map((c) => (
                                  <div
                                    key={c.chunk_id}
                                    className="rounded-md bg-muted/60 p-2.5 text-xs"
                                  >
                                    <div className="flex items-center justify-between font-medium">
                                      <span>
                                        Page {c.page_number}
                                        {c.section_title ? ` · ${c.section_title}` : ""}
                                      </span>
                                      <span className="text-muted-foreground">
                                        Score {c.relevance_score}
                                      </span>
                                    </div>
                                    <p className="mt-1 text-muted-foreground">{c.excerpt}</p>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </CardContent>
                  </Card>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}

