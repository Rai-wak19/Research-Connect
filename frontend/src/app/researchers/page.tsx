"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Search, Send, UserCheck, Users, X } from "lucide-react";
import { apiRequest, ApiError } from "@/lib/api";
import type { CollaborationRequest, PublicProfile } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export default function ResearchersPage() {
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<"discover" | "requests" | "connections">("discover");
  const [q, setQ] = useState("");
  const [institution, setInstitution] = useState("");
  const [inviteTarget, setInviteTarget] = useState<PublicProfile | null>(null);
  const [inviteMessage, setInviteMessage] = useState("");
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const params = new URLSearchParams();
  if (q.trim()) params.set("q", q.trim());
  if (institution.trim()) params.set("institution", institution.trim());

  const { data: researchers, isLoading } = useQuery({
    queryKey: ["discover-researchers", params.toString()],
    queryFn: () => apiRequest<PublicProfile[]>(`/collaborators/discover?${params.toString()}`),
  });

  const { data: requests } = useQuery({
    queryKey: ["collab-requests"],
    queryFn: () =>
      apiRequest<{ incoming: CollaborationRequest[]; outgoing: CollaborationRequest[] }>(
        "/collaborators/requests"
      ),
  });

  const { data: connections } = useQuery({
    queryKey: ["collab-connections"],
    queryFn: () => apiRequest<PublicProfile[]>("/collaborators/connections"),
  });

  const sendReqMutation = useMutation({
    mutationFn: () =>
      apiRequest("/collaborators/requests", {
        method: "POST",
        body: JSON.stringify({
          receiver_id: inviteTarget!.id,
          message: inviteMessage.trim() || null,
        }),
      }),
    onSuccess: () => {
      setInviteTarget(null);
      setInviteMessage("");
      setFeedback({ type: "success", text: "Collaboration request sent." });
      queryClient.invalidateQueries({ queryKey: ["discover-researchers"] });
      queryClient.invalidateQueries({ queryKey: ["collab-requests"] });
    },
    onError: (err) => {
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Could not send request.",
      });
    },
  });

  const respondMutation = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "accept" | "reject" | "withdraw" }) =>
      apiRequest(`/collaborators/requests/${id}/${action}`, { method: "POST" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["collab-requests"] });
      queryClient.invalidateQueries({ queryKey: ["collab-connections"] });
      queryClient.invalidateQueries({ queryKey: ["discover-researchers"] });
    },
  });

  const pendingIncomingCount =
    requests?.incoming.filter((r) => r.status === "pending").length ?? 0;

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
              Researcher Discovery &amp; Collaboration
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Connect with scholars sharing aligned research interests and complementary skills.
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant={tab === "discover" ? "default" : "outline"}
              size="sm"
              onClick={() => setTab("discover")}
            >
              Discover
            </Button>
            <Button
              variant={tab === "requests" ? "default" : "outline"}
              size="sm"
              onClick={() => setTab("requests")}
            >
              Requests {pendingIncomingCount > 0 ? `(${pendingIncomingCount})` : ""}
            </Button>
            <Button
              variant={tab === "connections" ? "default" : "outline"}
              size="sm"
              onClick={() => setTab("connections")}
            >
              Collaborators ({connections?.length ?? 0})
            </Button>
          </div>
        </div>

        {feedback && (
          <Alert variant={feedback.type === "error" ? "error" : "success"}>{feedback.text}</Alert>
        )}

        {tab === "discover" && (
          <>
            <Card>
              <CardContent className="grid gap-3 p-4 sm:grid-cols-3">
                <div className="relative sm:col-span-2">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
                  <Input
                    value={q}
                    onChange={(e) => setQ(e.target.value)}
                    placeholder="Filter by name, research interest, or skill..."
                    className="pl-9"
                  />
                </div>
                <Input
                  value={institution}
                  onChange={(e) => setInstitution(e.target.value)}
                  placeholder="Filter by institution..."
                />
              </CardContent>
            </Card>

            {isLoading ? (
              <p className="text-sm text-muted-foreground">Searching discoverable researchers...</p>
            ) : !researchers?.length ? (
              <EmptyState
                icon={Users}
                title="No matching researchers found"
                description="No discoverable researcher profiles match your current filters."
              />
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {researchers.map((r) => (
                  <Card key={r.id}>
                    <CardHeader>
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <CardTitle>{r.full_name}</CardTitle>
                          <CardDescription>
                            {r.academic_role}
                            {r.institution ? ` · ${r.institution}` : ""}
                            {r.department ? ` (${r.department})` : ""}
                          </CardDescription>
                        </div>
                        {typeof r.match_score === "number" && (
                          <Badge variant="default">
                            {Math.round(r.match_score * 100)}% match
                          </Badge>
                        )}
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-3 text-sm">
                      {r.match_reason && (
                        <p className="rounded-md bg-accent/50 px-3 py-1.5 text-xs text-accent-foreground">
                          {r.match_reason}
                        </p>
                      )}
                      {r.bio && <p className="text-xs text-muted-foreground">{r.bio}</p>}
                      <div className="flex flex-wrap gap-1.5">
                        {r.research_interests.map((t) => (
                          <Badge key={t} variant="secondary">
                            {t}
                          </Badge>
                        ))}
                        {r.academic_skills.slice(0, 4).map((s) => (
                          <Badge key={s} variant="outline">
                            {s}
                          </Badge>
                        ))}
                      </div>
                      <div className="pt-2">
                        {r.connection_status === "connected" ? (
                          <Badge variant="success">
                            <UserCheck className="mr-1 h-3 w-3" />
                            Connected Collaborator
                          </Badge>
                        ) : r.connection_status === "pending_sent" ? (
                          <Badge variant="warning">Request Pending</Badge>
                        ) : r.connection_status === "pending_received" ? (
                          <Button size="sm" variant="outline" onClick={() => setTab("requests")}>
                            Respond to Request
                          </Button>
                        ) : (
                          <Button size="sm" onClick={() => setInviteTarget(r)}>
                            <Send className="h-3.5 w-3.5" />
                            Send Collaboration Request
                          </Button>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </>
        )}

        {tab === "requests" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Incoming Requests</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {!requests?.incoming.length ? (
                  <p className="text-sm text-muted-foreground">No incoming collaboration requests.</p>
                ) : (
                  requests.incoming.map((req) => (
                    <div key={req.id} className="rounded-lg border p-3 text-sm">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">{req.sender_name}</span>
                        <Badge variant="outline">{req.status}</Badge>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {req.sender_role}
                        {req.sender_institution ? ` · ${req.sender_institution}` : ""}
                      </p>
                      {req.message && <p className="mt-2 text-xs">{req.message}</p>}
                      {req.status === "pending" && (
                        <div className="mt-3 flex gap-2">
                          <Button
                            size="sm"
                            onClick={() => respondMutation.mutate({ id: req.id, action: "accept" })}
                          >
                            <Check className="h-3.5 w-3.5" />
                            Accept
                          </Button>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => respondMutation.mutate({ id: req.id, action: "reject" })}
                          >
                            <X className="h-3.5 w-3.5" />
                            Decline
                          </Button>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Outgoing Requests</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {!requests?.outgoing.length ? (
                  <p className="text-sm text-muted-foreground">No outgoing collaboration requests.</p>
                ) : (
                  requests.outgoing.map((req) => (
                    <div key={req.id} className="rounded-lg border p-3 text-sm">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">{req.receiver_name}</span>
                        <Badge variant="outline">{req.status}</Badge>
                      </div>
                      {req.message && <p className="mt-1.5 text-xs text-muted-foreground">{req.message}</p>}
                      {req.status === "pending" && (
                        <Button
                          size="sm"
                          variant="ghost"
                          className="mt-2"
                          onClick={() => respondMutation.mutate({ id: req.id, action: "withdraw" })}
                        >
                          Withdraw Request
                        </Button>
                      )}
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {tab === "connections" && (
          <div className="grid gap-4 md:grid-cols-2">
            {!connections?.length ? (
              <div className="md:col-span-2">
                <EmptyState
                  icon={Users}
                  title="No connected collaborators yet"
                  description="Send collaboration requests to researchers in the Discover tab to invite them into your research projects."
                />
              </div>
            ) : (
              connections.map((c) => (
                <Card key={c.id}>
                  <CardHeader>
                    <CardTitle>{c.full_name}</CardTitle>
                    <CardDescription>
                      {c.academic_role}
                      {c.institution ? ` · ${c.institution}` : ""}
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="flex flex-wrap gap-1.5">
                      {c.research_interests.map((t) => (
                        <Badge key={t} variant="secondary">{t}</Badge>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              ))
            )}
          </div>
        )}

        {inviteTarget && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <Card className="w-full max-w-md">
              <CardHeader>
                <CardTitle>Connect with {inviteTarget.full_name}</CardTitle>
                <CardDescription>
                  Introduce your research topic or how you would like to collaborate.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <Textarea
                  value={inviteMessage}
                  onChange={(e) => setInviteMessage(e.target.value)}
                  placeholder="Hi, I am working on related NLP retrieval experiments and would love to connect..."
                />
                <div className="flex justify-end gap-2">
                  <Button variant="outline" onClick={() => setInviteTarget(null)}>
                    Cancel
                  </Button>
                  <Button
                    onClick={() => sendReqMutation.mutate()}
                    disabled={sendReqMutation.isPending}
                  >
                    Send Request
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </AppShell>
  );
}

