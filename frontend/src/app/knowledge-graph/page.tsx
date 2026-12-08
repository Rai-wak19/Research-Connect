"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Network, Search } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { GraphNode, KnowledgeGraphData } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { KnowledgeGraphCanvas } from "@/components/research/knowledge-graph-canvas";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export default function KnowledgeGraphPage() {
  const [topicInput, setTopicInput] = useState("");
  const [topicFilter, setTopicFilter] = useState("");
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);

  const qs = topicFilter ? `?topic=${encodeURIComponent(topicFilter)}` : "";
  const { data, isLoading } = useQuery({
    queryKey: ["knowledge-graph", topicFilter],
    queryFn: () => apiRequest<KnowledgeGraphData>(`/research/knowledge-graph${qs}`),
  });

  const neighborEdges =
    selectedNode && data
      ? data.edges.filter((e) => e.source === selectedNode.id || e.target === selectedNode.id)
      : [];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
              Research Knowledge Graph
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Explore grounded relationships between papers, authors, institutions, and research
              topics.
            </p>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setSelectedNode(null);
              setTopicFilter(topicInput.trim());
            }}
            className="flex gap-2"
          >
            <Input
              value={topicInput}
              onChange={(e) => setTopicInput(e.target.value)}
              placeholder="Filter by topic..."
              className="w-56"
            />
            <Button type="submit" variant="outline">
              <Search className="h-4 w-4" />
              Filter
            </Button>
          </form>
        </div>

        {isLoading ? (
          <p className="text-sm text-muted-foreground">Building NetworkX graph...</p>
        ) : !data?.nodes.length ? (
          <EmptyState
            icon={Network}
            title="No graph relationships available yet"
            description="Search or save papers first so ResearchConnect AI can construct paper, author, and topic connections."
            action={
              <Link href="/search">
                <Button>Search Papers</Button>
              </Link>
            }
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <KnowledgeGraphCanvas
                nodes={data.nodes}
                edges={data.edges}
                selectedNodeId={selectedNode?.id || null}
                onSelectNode={(n) => setSelectedNode(n)}
              />
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Node Inspector</CardTitle>
                <CardDescription>
                  {data.stats.papers_count} papers · {data.stats.authors_count} authors ·{" "}
                  {data.stats.topics_count} topics
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                {!selectedNode ? (
                  <p className="text-muted-foreground">
                    Click any node in the graph to inspect its metadata and highlight connected
                    entities.
                  </p>
                ) : (
                  <>
                    <div>
                      <Badge className="uppercase">{selectedNode.node_type}</Badge>
                      <h3 className="mt-2 font-semibold leading-snug">{selectedNode.label}</h3>
                    </div>

                    {selectedNode.node_type === "paper" &&
                      typeof selectedNode.metadata.paper_id === "string" && (
                        <div className="space-y-1 text-xs text-muted-foreground">
                          <p>Year: {String(selectedNode.metadata.year || "n.d.")}</p>
                          <p>Citations: {String(selectedNode.metadata.citation_count || 0)}</p>
                          <p>Venue: {String(selectedNode.metadata.venue || "—")}</p>
                          <Link
                            href={`/papers/${selectedNode.metadata.paper_id}`}
                            className="inline-block pt-1 font-medium text-primary hover:underline"
                          >
                            Open Paper Details →
                          </Link>
                        </div>
                      )}

                    <div className="border-t pt-3">
                      <p className="text-xs font-semibold uppercase text-muted-foreground">
                        Connections ({neighborEdges.length})
                      </p>
                      <ul className="mt-2 max-h-60 space-y-1.5 overflow-y-auto text-xs">
                        {neighborEdges.map((e, i) => {
                          const otherId = e.source === selectedNode.id ? e.target : e.source;
                          const other = data.nodes.find((n) => n.id === otherId);
                          return (
                            <li key={i} className="rounded border p-2">
                              <span className="font-medium">{e.relationship.replace("_", " ")}</span>
                              {e.is_inferred && (
                                <Badge variant="outline" className="ml-1.5 text-[10px]">
                                  inferred
                                </Badge>
                              )}
                              <p className="mt-0.5 text-muted-foreground">
                                {other?.label || otherId}
                              </p>
                            </li>
                          );
                        })}
                      </ul>
                    </div>
                  </>
                )}
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </AppShell>
  );
}

