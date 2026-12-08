"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookMarked, Copy, FolderPlus, Pencil, Plus, Search, StickyNote, Trash2, X } from "lucide-react";
import { apiRequest, ApiError } from "@/lib/api";
import { formatDate, parseCommaTags } from "@/lib/utils";
import type { CitationExport, Paper, PaperCollection, ResearchNote } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { PaperCard } from "@/components/papers/paper-card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export default function LibraryPage() {
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<"saved" | "collections" | "notes">("saved");
  const [filterText, setFilterText] = useState("");
  const [colName, setColName] = useState("");
  const [colDesc, setColDesc] = useState("");

  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [noteTags, setNoteTags] = useState("");
  const [notePaperId, setNotePaperId] = useState("");

  const [editingNote, setEditingNote] = useState<{
    id: string;
    title: string;
    content: string;
    tags: string;
  } | null>(null);
  const [citeModal, setCiteModal] = useState<{ paper: Paper; fmt: "apa" | "ieee" | "bibtex" } | null>(
    null
  );
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: savedPapers } = useQuery({
    queryKey: ["saved-papers"],
    queryFn: () => apiRequest<Paper[]>("/papers/saved"),
  });

  const { data: collections } = useQuery({
    queryKey: ["collections"],
    queryFn: () => apiRequest<PaperCollection[]>("/papers/collections"),
  });

  const { data: notes } = useQuery({
    queryKey: ["notes"],
    queryFn: () => apiRequest<ResearchNote[]>("/notes"),
  });

  const { data: citationData } = useQuery({
    queryKey: ["lib-citation", citeModal?.paper.id, citeModal?.fmt],
    queryFn: () =>
      apiRequest<CitationExport>(
        `/papers/${citeModal!.paper.id}/citation?fmt=${citeModal!.fmt}`
      ),
    enabled: Boolean(citeModal),
  });

  const unsaveMutation = useMutation({
    mutationFn: (paper: Paper) => apiRequest(`/papers/${paper.id}/save`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["saved-papers"] }),
    onError: (e) => setErrorMsg(e instanceof ApiError ? e.detail : "Could not remove saved paper."),
  });

  const createColMutation = useMutation({
    mutationFn: () =>
      apiRequest("/papers/collections", {
        method: "POST",
        body: JSON.stringify({ name: colName.trim(), description: colDesc.trim() || null }),
      }),
    onSuccess: () => {
      setColName("");
      setColDesc("");
      queryClient.invalidateQueries({ queryKey: ["collections"] });
    },
    onError: (e) => setErrorMsg(e instanceof ApiError ? e.detail : "Could not create collection."),
  });

  const removeColPaperMutation = useMutation({
    mutationFn: ({ collectionId, paperId }: { collectionId: string; paperId: string }) =>
      apiRequest(`/papers/collections/${collectionId}/papers/${paperId}`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["collections"] }),
  });

  const createNoteMutation = useMutation({
    mutationFn: () =>
      apiRequest("/notes", {
        method: "POST",
        body: JSON.stringify({
          title: noteTitle.trim(),
          content: noteContent.trim(),
          tags: parseCommaTags(noteTags),
          paper_id: notePaperId || null,
        }),
      }),
    onSuccess: () => {
      setNoteTitle("");
      setNoteContent("");
      setNoteTags("");
      setNotePaperId("");
      queryClient.invalidateQueries({ queryKey: ["notes"] });
    },
    onError: (e) => setErrorMsg(e instanceof ApiError ? e.detail : "Could not save note."),
  });

  const updateNoteMutation = useMutation({
    mutationFn: (payload: { id: string; title: string; content: string; tags: string }) =>
      apiRequest(`/notes/${payload.id}`, {
        method: "PUT",
        body: JSON.stringify({
          title: payload.title.trim(),
          content: payload.content.trim(),
          tags: parseCommaTags(payload.tags),
        }),
      }),
    onSuccess: () => {
      setEditingNote(null);
      queryClient.invalidateQueries({ queryKey: ["notes"] });
    },
    onError: (e) => setErrorMsg(e instanceof ApiError ? e.detail : "Could not update note."),
  });

  const deleteNoteMutation = useMutation({
    mutationFn: (id: string) => apiRequest(`/notes/${id}`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notes"] }),
  });

  const q = filterText.trim().toLowerCase();
  const filteredSaved = (savedPapers || []).filter(
    (p) => !q || p.title.toLowerCase().includes(q) || (p.abstract || "").toLowerCase().includes(q)
  );
  const filteredNotes = (notes || []).filter(
    (n) => !q || n.title.toLowerCase().includes(q) || n.content.toLowerCase().includes(q)
  );

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
              Personal Research Library &amp; Notes
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Organize saved papers into collections and maintain structured literature notes.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant={tab === "saved" ? "default" : "outline"}
              onClick={() => setTab("saved")}
            >
              Saved Papers ({savedPapers?.length ?? 0})
            </Button>
            <Button
              size="sm"
              variant={tab === "collections" ? "default" : "outline"}
              onClick={() => setTab("collections")}
            >
              Collections ({collections?.length ?? 0})
            </Button>
            <Button
              size="sm"
              variant={tab === "notes" ? "default" : "outline"}
              onClick={() => setTab("notes")}
            >
              Notes ({notes?.length ?? 0})
            </Button>
          </div>
        </div>

        {errorMsg && <Alert variant="error">{errorMsg}</Alert>}

        <div className="relative max-w-md">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Search saved papers or notes..."
            className="pl-9"
          />
        </div>

        {tab === "saved" && (
          <div className="space-y-4">
            {!filteredSaved.length ? (
              <EmptyState
                icon={BookMarked}
                title="No saved papers"
                description="Save papers from Academic Search to build your personal reference library."
              />
            ) : (
              filteredSaved.map((p) => (
                <PaperCard
                  key={p.id}
                  paper={p}
                  onToggleSave={(item) => unsaveMutation.mutate(item)}
                  onExportCite={(item) => setCiteModal({ paper: item, fmt: "apa" })}
                />
              ))
            )}
          </div>
        )}

        {tab === "collections" && (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Create Collection</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-3 sm:flex-row">
                <Input
                  value={colName}
                  onChange={(e) => setColName(e.target.value)}
                  placeholder="Collection name (e.g., Thesis Chapter 2)"
                />
                <Input
                  value={colDesc}
                  onChange={(e) => setColDesc(e.target.value)}
                  placeholder="Optional description..."
                />
                <Button disabled={!colName.trim()} onClick={() => createColMutation.mutate()}>
                  <FolderPlus className="h-4 w-4" />
                  Create
                </Button>
              </CardContent>
            </Card>

            {!collections?.length ? (
              <EmptyState
                icon={FolderPlus}
                title="No collections yet"
                description="Create a collection above, then add papers from any paper detail page."
              />
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {collections.map((c) => (
                  <Card key={c.id}>
                    <CardHeader>
                      <div className="flex items-center justify-between">
                        <CardTitle>{c.name}</CardTitle>
                        <Badge variant="secondary">{c.paper_count} papers</Badge>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-2 text-sm">
                      {c.description && <p className="text-muted-foreground">{c.description}</p>}
                      {c.papers.length === 0 ? (
                        <p className="text-xs text-muted-foreground">No papers added yet.</p>
                      ) : (
                        <ul className="space-y-1.5 text-xs">
                          {c.papers.map((p) => (
                            <li key={p.id} className="flex items-center justify-between gap-2">
                              <Link
                                href={`/papers/${p.id}`}
                                className="truncate font-medium hover:text-primary"
                              >
                                • {p.title}
                              </Link>
                              <button
                                onClick={() =>
                                  removeColPaperMutation.mutate({
                                    collectionId: c.id,
                                    paperId: p.id,
                                  })
                                }
                                className="shrink-0 text-muted-foreground hover:text-destructive"
                                title="Remove from collection"
                                aria-label="Remove paper from collection"
                              >
                                <X className="h-3.5 w-3.5" />
                              </button>
                            </li>
                          ))}
                        </ul>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        )}

        {tab === "notes" && (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>New Research Note</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid gap-3 sm:grid-cols-2">
                  <Input
                    value={noteTitle}
                    onChange={(e) => setNoteTitle(e.target.value)}
                    placeholder="Note title..."
                  />
                  <select
                    value={notePaperId}
                    onChange={(e) => setNotePaperId(e.target.value)}
                    className="flex h-9 rounded-md border border-input bg-background px-2 text-sm"
                  >
                    <option value="">Associate with saved paper (optional)...</option>
                    {savedPapers?.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.title.slice(0, 70)}
                      </option>
                    ))}
                  </select>
                </div>
                <Textarea
                  value={noteContent}
                  onChange={(e) => setNoteContent(e.target.value)}
                  placeholder="Write synthesis, methodology critiques, or quotes..."
                />
                <div className="flex flex-wrap gap-3">
                  <Input
                    value={noteTags}
                    onChange={(e) => setNoteTags(e.target.value)}
                    placeholder="Tags (comma-separated)"
                    className="max-w-xs"
                  />
                  <Button
                    disabled={!noteTitle.trim() || !noteContent.trim()}
                    onClick={() => createNoteMutation.mutate()}
                  >
                    <Plus className="h-4 w-4" />
                    Save Note
                  </Button>
                </div>
              </CardContent>
            </Card>

            {!filteredNotes.length ? (
              <EmptyState
                icon={StickyNote}
                title="No research notes yet"
                description="Capture structured notes linked to papers or topics above."
              />
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {filteredNotes.map((n) => (
                  <Card key={n.id}>
                    <CardHeader className="flex flex-row items-start justify-between">
                      <div>
                        <CardTitle>{n.title}</CardTitle>
                        {n.paper_title && (
                          <p className="mt-1 text-xs text-primary">Paper: {n.paper_title}</p>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() =>
                            setEditingNote({
                              id: n.id,
                              title: n.title,
                              content: n.content,
                              tags: n.tags.join(", "),
                            })
                          }
                          className="text-muted-foreground hover:text-primary"
                          aria-label="Edit note"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          onClick={() => deleteNoteMutation.mutate(n.id)}
                          className="text-muted-foreground hover:text-destructive"
                          aria-label="Delete note"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3 text-sm">
                      {editingNote?.id === n.id ? (
                        <div className="space-y-2.5">
                          <Input
                            value={editingNote.title}
                            onChange={(e) =>
                              setEditingNote({ ...editingNote, title: e.target.value })
                            }
                          />
                          <Textarea
                            value={editingNote.content}
                            onChange={(e) =>
                              setEditingNote({ ...editingNote, content: e.target.value })
                            }
                          />
                          <Input
                            value={editingNote.tags}
                            onChange={(e) =>
                              setEditingNote({ ...editingNote, tags: e.target.value })
                            }
                            placeholder="Tags (comma-separated)"
                          />
                          <div className="flex gap-2">
                            <Button
                              size="sm"
                              onClick={() => updateNoteMutation.mutate(editingNote)}
                            >
                              Save
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => setEditingNote(null)}
                            >
                              Cancel
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <p className="whitespace-pre-line text-muted-foreground">{n.content}</p>
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                            <div className="flex flex-wrap gap-1">
                              {n.tags.map((t) => (
                                <Badge key={t} variant="outline">
                                  {t}
                                </Badge>
                              ))}
                            </div>
                            <span className="text-muted-foreground">
                              {formatDate(n.updated_at)}
                            </span>
                          </div>
                        </>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        )}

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
                    before final submission.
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
      </div>
    </AppShell>
  );
}
