"use client";

import React from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Sparkles, X } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { Paper, Recommendation } from "@/types/api";
import { AppShell } from "@/components/layout/app-shell";
import { PaperCard } from "@/components/papers/paper-card";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";

export default function RecommendationsPage() {
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["recommendations"],
    queryFn: () => apiRequest<Recommendation[]>("/research/recommendations?limit=15"),
  });

  const saveMutation = useMutation({
    mutationFn: (paper: Paper) =>
      apiRequest(`/papers/${paper.id}/save`, {
        method: paper.is_saved ? "DELETE" : "POST",
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["recommendations"] }),
  });

  const dismissMutation = useMutation({
    mutationFn: (paperId: string) =>
      apiRequest(`/research/recommendations/${paperId}/dismiss`, { method: "POST" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["recommendations"] }),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
            Personalized Paper Recommendations
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Computed from your research interests, saved/viewed reading history, and active
            projects.
          </p>
        </div>

        {isLoading ? (
          <p className="text-sm text-muted-foreground">Computing recommendations...</p>
        ) : !data?.length ? (
          <EmptyState
            icon={Sparkles}
            title="No recommendations available yet"
            description="Add research interests in Settings or search and save papers to generate tailored recommendations."
            action={
              <Link href="/search">
                <Button>Search Papers</Button>
              </Link>
            }
          />
        ) : (
          <div className="space-y-4">
            {data.map((rec) => (
              <div key={rec.paper.id} className="relative">
                <PaperCard
                  paper={rec.paper}
                  reason={rec.reason}
                  score={rec.score}
                  onToggleSave={(p) => saveMutation.mutate(p)}
                />
                <button
                  onClick={() => dismissMutation.mutate(rec.paper.id)}
                  className="absolute right-4 top-4 rounded-md p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                  title="Dismiss recommendation"
                  aria-label="Dismiss recommendation"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}

