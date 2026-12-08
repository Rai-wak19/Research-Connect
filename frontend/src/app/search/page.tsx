"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy, Filter, Loader2, Scale, Search, X } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { CitationExport, Paper, PaperSearchResponse } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { PaperCard } from "@/components/papers/paper-card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export default function SearchPage() {
  const queryClient = useQueryClient();
  const [queryInput, setQueryInput] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [source, setSource] = useState("all");
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [author, setAuthor] = useState("");
  const [field, setField] = useState("");
  const [pubType, setPubType] = useState("");
  const [openAccessOnly, setOpenAccessOnly] = useState(false);
  const [sort, setSort] = useState<"relevance" | "citations" | "newest">("relevance");
  const [semantic, setSemantic] = useState(true);
  const [showFilters, setShowFilters] = useState(false);

  const [comparePapers, setComparePapers] = useState<Paper[]>([]);
  const [compareOpen, setCompareOpen] = useState(false);
  const [citeModal, setCiteModal] = useState<{ paper: Paper; fmt: "apa" | "ieee" | "bibtex" } | null>(
    null
  );

  const searchParams = new URLSearchParams();
  if (submittedQuery) searchParams.set("q", submittedQuery);
  searchParams.set("source", source);
  if (yearFrom) searchParams.set("year_from", yearFrom);
  if (yearTo) searchParams.set("year_to", yearTo);
  if (author) searchParams.set("author", author);
  if (field) searchParams.set("field", field);
  if (pubType) searchParams.set("publication_type", pubType);
  if (openAccessOnly) searchParams.set("open_access_only", "true");
  searchParams.set("sort", sort);
  searchParams.set("semantic", String(semantic));
  searchParams.set("limit", "15");

  const { data, isFetching, error } = useQuery({
    queryKey: ["paper-search", searchParams.toString()],
    queryFn: () =>
      apiRequest<PaperSearchResponse>(`/papers/search?${searchParams.toString()}`),
    enabled: Boolean(submittedQuery || author || field || yearFrom || yearTo),
  });

  const { data: citationData } = useQuery({
    queryKey: ["citation", citeModal?.paper.id, citeModal?.fmt],
    queryFn: () =>
      apiRequest<CitationExport>(
        `/papers/${citeModal!.paper.id}/citation?fmt=${citeModal!.fmt}`
      ),
    enabled: Boolean(citeModal),
  });

  const saveMutation = useMutation({
    mutationFn: (paper: Paper) =>
      apiRequest(`/papers/${paper.id}/save`, {
        method: paper.is_saved ? "DELETE" : "POST",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["paper-search"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setSubmittedQuery(queryInput.trim());
  };

  const toggleCompare = (paper: Paper) => {
    setComparePapers((prev) => {
      if (prev.some((p) => p.id === paper.id)) {
        return prev.filter((p) => p.id !== paper.id);
      }
      if (prev.length >= 4) return prev;
      return [...prev, paper];
    });
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
              Academic Paper Discovery
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Search live academic metadata across OpenAlex, Crossref, and Semantic Scholar.
            </p>
          </div>
          {comparePapers.length >= 2 && (
            <Button onClick={() => setCompareOpen(true)}>
              <Scale className="h-4 w-4" />
              Compare {comparePapers.length} Papers
            </Button>
          )}
        </div>

        {/* Search Bar + Filter Toggle */}
        <Card>
          <CardContent className="p-4 sm:p-5">
            <form onSubmit={handleSearch} className="flex flex-col gap-3 sm:flex-row">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  value={queryInput}
                  onChange={(e) => setQueryInput(e.target.value)}
                  placeholder="Search by title, research topic, keywords, author, or DOI (e.g., 10.1038/...)"
                  className="pl-9"
                />
              </div>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setShowFilters((v) => !v)}
                >
                  <Filter className="h-4 w-4" />
                  Filters
                </Button>
                <Button type="submit" disabled={isFetching}>
                  {isFetching && <Loader2 className="h-4 w-4 animate-spin" />}
                  Search
                </Button>
              </div>
            </form>

            {showFilters && (
              <div className="mt-4 grid gap-4 border-t pt-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="space-y-1">
                  <Label>Academic Source</Label>
                  <select
                    value={source}
                    onChange={(e) => setSource(e.target.value)}
                    className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  >
                    <option value="all">All Sources</option>
                    <option value="openalex">OpenAlex</option>
                    <option value="crossref">Crossref</option>
                    <option value="semantic_scholar">Semantic Scholar</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <Label>Sort Order</Label>
                  <select
                    value={sort}
                    onChange={(e) => setSort(e.target.value as "relevance" | "citations" | "newest")}
                    className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                  >
                    <option value="relevance">Relevance</option>
                    <option value="citations">Most Cited</option>
                    <option value="newest">Newest First</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <Label>Year From</Label>
                  <Input
                    type="number"
                    placeholder="2020"
                    value={yearFrom}
                    onChange={(e) => setYearFrom(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <Label>Year To</Label>
                  <Input
                    type="number"
                    placeholder="2026"
                    value={yearTo}
                    onChange={(e) => setYearTo(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <Label>Author Name</Label>
                  <Input
                    placeholder="e.g., Yoshua Bengio"
                    value={author}
                    onChange={(e) => setAuthor(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <Label>Research Field</Label>
                  <Input
                    placeholder="e.g., Computer Science"
                    value={field}
                    onChange={(e) => setField(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <Label>Publication Type</Label>
                  <Input
                    placeholder="e.g., article, proceedings"
                    value={pubType}
                    onChange={(e) => setPubType(e.target.value)}
                  />
                </div>

                <div className="flex flex-col justify-end gap-2">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={openAccessOnly}
                      onChange={(e) => setOpenAccessOnly(e.target.checked)}
                    />
                    Open Access Only
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={semantic}
                      onChange={(e) => setSemantic(e.target.checked)}
                    />
                    Semantic Ranking (when configured)
                  </label>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {error && (
          <Alert variant="error" title="Search failed">
            {(error as Error).message}
          </Alert>
        )}

        {data?.notice && (
          <Alert variant="info" title="Search mode notice">
            {data.notice}
          </Alert>
        )}

        {!data && !isFetching && (
          <EmptyState
            icon={Search}
            title="Start discovering academic literature"
            description="Enter a topic like 'machine learning for crop diseases', an author name, or a DOI above."
          />
        )}

        {data && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-muted-foreground">
              <span>
                Showing {data.results.length} of {data.total} results · Mode:{" "}
                <strong className="text-foreground">{data.search_mode.replace("_", " ")}</strong>
              </span>
              <span>Sources: {data.sources_queried.join(", ")}</span>
            </div>

            {data.results.length === 0 ? (
              <EmptyState
                icon={Search}
                title="No matching papers found"
                description="Try broadening your keywords or relaxing publication year and open-access filters."
              />
            ) : (
              <div className="grid gap-4">
                {data.results.map((paper) => (
                  <PaperCard
                    key={paper.id}
                    paper={paper}
                    onToggleSave={(p) => saveMutation.mutate(p)}
                    onExportCite={(p) => setCiteModal({ paper: p, fmt: "apa" })}
                    selectedForCompare={comparePapers.some((c) => c.id === paper.id)}
                    onToggleCompare={toggleCompare}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {/* Citation Export Modal */}
        {citeModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <Card className="w-full max-w-lg">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Export Citation</CardTitle>
                <button onClick={() => setCiteModal(null)} aria-label="Close modal">
                  <X className="h-4 w-4" />
                </button>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex gap-2">
                  {(["apa", "ieee", "bibtex"] as const).map((f) => (
                    <Button
                      key={f}
                      size="sm"
                      variant={citeModal.fmt === f ? "default" : "outline"}
                      onClick={() => setCiteModal({ ...citeModal, fmt: f })}
                    >
                      {f.toUpperCase()}
                    </Button>
                  ))}
                </div>
                {citationData?.missing_fields && citationData.missing_fields.length > 0 && (
                  <Alert variant="warning">
                    Missing metadata fields ({citationData.missing_fields.join(", ")}). Review
                    and complete before final submission.
                  </Alert>
                )}
                <pre className="whitespace-pre-wrap rounded-lg border bg-muted p-3 text-xs">
                  {citationData?.citation || "Formatting citation..."}
                </pre>
                <Button
                  size="sm"
                  onClick={() => {
                    if (citationData?.citation) {
                      navigator.clipboard.writeText(citationData.citation);
                    }
                  }}
                >
                  <Copy className="h-3.5 w-3.5" />
                  Copy Citation
                </Button>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Paper Comparison Modal */}
        {compareOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <Card className="max-h-[85vh] w-full max-w-5xl overflow-y-auto">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Compare Papers ({comparePapers.length})</CardTitle>
                <button onClick={() => setCompareOpen(false)} aria-label="Close comparison">
                  <X className="h-4 w-4" />
                </button>
              </CardHeader>
              <CardContent>
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                  {comparePapers.map((p) => (
                    <div key={p.id} className="space-y-2 rounded-lg border p-3 text-xs">
                      <p className="font-semibold text-sm leading-snug">{p.title}</p>
                      <p><strong>Year:</strong> {p.publication_year || "n.d."}</p>
                      <p><strong>Venue:</strong> {p.venue || "—"}</p>
                      <p><strong>Citations:</strong> {p.citation_count}</p>
                      <p><strong>Open Access:</strong> {p.is_open_access ? "Yes" : "No"}</p>
                      <p><strong>Fields:</strong> {p.fields_of_study.join(", ") || "—"}</p>
                      <p className="text-muted-foreground">
                        <strong>Abstract:</strong> {p.abstract || "Not available"}
                      </p>
                      <Button
                        size="sm"
                        variant="ghost"
                        className="w-full"
                        onClick={() => toggleCompare(p)}
                      >
                        Remove
                      </Button>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </AppShell>
  );
}

