"use client";

import React from "react";
import Link from "next/link";
import { Bookmark, BookmarkCheck, ExternalLink, FileText, Quote, Scale } from "lucide-react";
import type { Paper } from "@/types/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

interface PaperCardProps {
  paper: Paper;
  onToggleSave?: (paper: Paper) => void;
  onExportCite?: (paper: Paper) => void;
  selectedForCompare?: boolean;
  onToggleCompare?: (paper: Paper) => void;
  reason?: string;
  score?: number;
}

export function PaperCard({
  paper,
  onToggleSave,
  onExportCite,
  selectedForCompare,
  onToggleCompare,
  reason,
  score,
}: PaperCardProps) {
  const authorLine =
    paper.authors.length > 0
      ? paper.authors
          .slice(0, 4)
          .map((a) => a.author_name)
          .join(", ") + (paper.authors.length > 4 ? ` +${paper.authors.length - 4}` : "")
      : "Authors unavailable";

  return (
    <Card className="hover:shadow-md">
      <CardContent className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <Badge variant="secondary" className="uppercase">
              {paper.source.replace("_", " ")}
            </Badge>
            {paper.publication_year && <Badge variant="outline">{paper.publication_year}</Badge>}
            {paper.is_open_access && <Badge variant="success">Open Access</Badge>}
            {typeof (score ?? paper.similarity_score) === "number" && (
              <Badge variant="default">
                Match {Math.round(((score ?? paper.similarity_score) || 0) * 100)}%
              </Badge>
            )}
          </div>
          <span className="text-xs text-muted-foreground">
            {paper.citation_count} citations
          </span>
        </div>

        <Link
          href={`/papers/${paper.id}`}
          className="mt-2.5 block text-base font-semibold leading-snug hover:text-primary"
        >
          {paper.title}
        </Link>

        <p className="mt-1 text-xs text-muted-foreground">
          {authorLine}
          {paper.venue ? ` · ${paper.venue}` : ""}
        </p>

        {paper.abstract ? (
          <p className="mt-2.5 line-clamp-3 text-sm leading-relaxed text-muted-foreground">
            {paper.abstract}
          </p>
        ) : (
          <p className="mt-2.5 text-xs italic text-muted-foreground">
            Abstract not provided by source metadata.
          </p>
        )}

        {reason && (
          <p className="mt-2.5 rounded-md bg-accent/50 px-3 py-1.5 text-xs text-accent-foreground">
            {reason}
          </p>
        )}

        {paper.fields_of_study.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {paper.fields_of_study.slice(0, 4).map((f) => (
              <span key={f} className="rounded bg-muted px-2 py-0.5 text-[11px] text-muted-foreground">
                {f}
              </span>
            ))}
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center gap-2 border-t pt-3">
          <Link href={`/papers/${paper.id}`}>
            <Button size="sm" variant="outline">
              <FileText className="h-3.5 w-3.5" />
              Details
            </Button>
          </Link>

          {onToggleSave && (
            <Button
              size="sm"
              variant={paper.is_saved ? "secondary" : "outline"}
              onClick={() => onToggleSave(paper)}
            >
              {paper.is_saved ? (
                <>
                  <BookmarkCheck className="h-3.5 w-3.5 text-primary" />
                  Saved
                </>
              ) : (
                <>
                  <Bookmark className="h-3.5 w-3.5" />
                  Save
                </>
              )}
            </Button>
          )}

          {onExportCite && (
            <Button size="sm" variant="outline" onClick={() => onExportCite(paper)}>
              <Quote className="h-3.5 w-3.5" />
              Cite
            </Button>
          )}

          {onToggleCompare && (
            <Button
              size="sm"
              variant={selectedForCompare ? "default" : "outline"}
              onClick={() => onToggleCompare(paper)}
            >
              <Scale className="h-3.5 w-3.5" />
              {selectedForCompare ? "Selected" : "Compare"}
            </Button>
          )}

          {(paper.open_access_url || paper.source_url) && (
            <a
              href={paper.open_access_url || paper.source_url || "#"}
              target="_blank"
              rel="noreferrer"
              className="ml-auto inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
            >
              Original Source
              <ExternalLink className="h-3 w-3" />
            </a>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

