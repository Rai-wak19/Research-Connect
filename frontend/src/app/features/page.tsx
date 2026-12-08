import Link from "next/link";
import { PublicNavbar } from "@/components/layout/public-navbar";
import { PublicFooter } from "@/components/layout/public-footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const MODULES = [
  {
    name: "Academic Paper Discovery",
    details:
      "Search OpenAlex, Crossref, and Semantic Scholar by title, abstract, topic, author, or DOI. Filter by publication year, open-access status, field, and publication type.",
  },
  {
    name: "AI Paper Analyzer & Grounded RAG Q&A",
    details:
      "Upload PDFs you are authorized to use. PyMuPDF extracts clean page-indexed text and detects scanned PDFs gracefully. Ask targeted questions and receive answers citing page numbers and sections.",
  },
  {
    name: "Research Gap Discovery",
    details:
      "Analyze a corpus of retrieved abstracts to identify recurring methodologies, frequently studied problems, explicit limitations, and qualified potential research directions.",
  },
  {
    name: "Paper Recommendation Engine",
    details:
      "Discover relevant papers based on your stated research interests, saved/viewed reading history, and active project topics using semantic embeddings or TF-IDF similarity.",
  },
  {
    name: "Interactive Knowledge Graph",
    details:
      "Visualize connections across papers, authors, institutions, topics, and citation links built with NetworkX, clearly distinguishing direct metadata from inferred topic similarity.",
  },
  {
    name: "Collaboration, Projects, Notes & Proposals",
    details:
      "Match with researchers, manage shared project tasks and milestones, export APA/IEEE/BibTeX citations, organize collections, and structure proposal drafts requiring human review.",
  },
];

export default function FeaturesPage() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <PublicNavbar />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-14 sm:px-6">
        <div className="max-w-2xl">
          <h1 className="font-serif text-4xl font-semibold tracking-tight">Platform Features</h1>
          <p className="mt-3 text-muted-foreground">
            Every module in ResearchConnect AI is built on real academic metadata, PostgreSQL
            storage, and transparent AI boundaries.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-2">
          {MODULES.map((m) => (
            <Card key={m.name}>
              <CardHeader>
                <CardTitle>{m.name}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-relaxed text-muted-foreground">{m.details}</p>
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="mt-12 flex gap-3">
          <Link href="/register">
            <Button size="lg">Start Researching</Button>
          </Link>
          <Link href="/about">
            <Button size="lg" variant="outline">
              About Our Approach
            </Button>
          </Link>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}

