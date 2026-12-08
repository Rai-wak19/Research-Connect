import Link from "next/link";
import {
  ArrowRight,
  BookMarked,
  CheckCircle2,
  FileSearch,
  FolderKanban,
  Lightbulb,
  Network,
  Search,
  ShieldCheck,
  Users,
} from "lucide-react";
import { PublicNavbar } from "@/components/layout/public-navbar";
import { PublicFooter } from "@/components/layout/public-footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const CORE_FEATURES = [
  {
    icon: Search,
    title: "Multi-Source Academic Search",
    description:
      "Query verified metadata across OpenAlex, Crossref, and Semantic Scholar with semantic vector ranking and keyword fallbacks.",
  },
  {
    icon: FileSearch,
    title: "Grounded PDF Paper Analyzer",
    description:
      "Extract text from permitted PDFs, distinguish author-stated facts from AI interpretation, and ask questions with page-level citations.",
  },
  {
    icon: Lightbulb,
    title: "Evidence-Backed Gap Discovery",
    description:
      "Synthesize themes, methodologies, and stated limitations across retrieved literature to surface qualified, underexplored directions.",
  },
  {
    icon: Network,
    title: "Research Knowledge Graph",
    description:
      "Explore interactive NetworkX graphs linking papers, authors, institutions, topics, and citation metadata.",
  },
  {
    icon: Users,
    title: "Academic Collaborator Matching",
    description:
      "Discover scholars with overlapping interests and skills while preserving personal email privacy and profile visibility controls.",
  },
  {
    icon: FolderKanban,
    title: "Structured Project & Reference Hub",
    description:
      "Manage research tasks, milestones, shared paper collections, research notes, APA/IEEE/BibTeX citations, and proposal drafts.",
  },
];

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Discover Relevant Literature",
    detail:
      "Search by title, topic, author, or DOI across open academic registries and save key papers into organized collections.",
  },
  {
    step: "02",
    title: "Analyze & Verify Sources",
    detail:
      "Upload PDFs you have permission to use, inspect extracted passages, and run RAG Q&A grounded in page and section citations.",
  },
  {
    step: "03",
    title: "Identify Potential Directions",
    detail:
      "Map topic relationships in the knowledge graph and synthesize potential research gaps backed by retrieved abstracts and limitations.",
  },
  {
    step: "04",
    title: "Collaborate & Execute",
    detail:
      "Connect with aligned researchers, organize team tasks and milestones, and structure proposal drafts with verified references.",
  },
];

export default function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <PublicNavbar />

      <main className="flex-1">
        {/* Hero */}
        <section className="border-b bg-gradient-to-b from-background via-background to-accent/30 py-16 sm:py-24">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="mx-auto max-w-3xl text-center">
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border bg-card px-3.5 py-1 text-xs font-medium text-muted-foreground shadow-sm">
                <ShieldCheck className="h-3.5 w-3.5 text-primary" />
                Built for Academic Integrity & Open Metadata Discovery
              </div>
              <h1 className="font-serif text-4xl font-semibold tracking-tight text-foreground sm:text-5xl lg:text-6xl">
                One workspace to discover, verify, and collaborate on academic research.
              </h1>
              <p className="mt-6 text-base leading-relaxed text-muted-foreground sm:text-lg">
                ResearchConnect AI brings together multi-registry paper search, grounded PDF
                analysis, evidence-linked gap exploration, knowledge graphs, and project management
                for university students, lecturers, and independent scholars.
              </p>
              <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
                <Link href="/register">
                  <Button size="lg" className="gap-2">
                    Start Researching
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                <Link href="/features">
                  <Button size="lg" variant="outline">
                    Explore Features
                  </Button>
                </Link>
              </div>
            </div>

            {/* Product Architecture Preview Card */}
            <div className="mx-auto mt-14 max-w-5xl rounded-2xl border bg-card p-4 shadow-md sm:p-6">
              <div className="flex items-center justify-between border-b pb-3">
                <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                  <span className="h-2.5 w-2.5 rounded-full bg-primary/70" />
                  ResearchConnect Workspace Overview
                </div>
                <span className="rounded bg-accent px-2 py-0.5 text-[11px] font-medium text-accent-foreground">
                  Live API + PostgreSQL + pgvector
                </span>
              </div>
              <div className="mt-5 grid gap-4 md:grid-cols-3">
                <div className="rounded-xl border bg-background p-4">
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    <Search className="h-4 w-4 text-primary" />
                    Literature Discovery
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                    Unified search across OpenAlex, Crossref, and Semantic Scholar with year,
                    open-access, author, and field filters.
                  </p>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px]">OpenAlex</span>
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px]">Crossref</span>
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px]">BibTeX / APA</span>
                  </div>
                </div>
                <div className="rounded-xl border bg-background p-4">
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    <FileSearch className="h-4 w-4 text-primary" />
                    Grounded RAG & Gaps
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                    PyMuPDF extraction and retrieval-augmented Q&A that cites exact page numbers and
                    separates stated facts from AI interpretation.
                  </p>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px]">Page Citations</span>
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px]">No Fabricated Refs</span>
                  </div>
                </div>
                <div className="rounded-xl border bg-background p-4">
                  <div className="flex items-center gap-2 text-sm font-semibold">
                    <FolderKanban className="h-4 w-4 text-primary" />
                    Projects & Collaboration
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                    Invite accepted collaborators with role-based permissions, track milestones and
                    tasks, and organize shared reading lists.
                  </p>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px]">Role Access</span>
                    <span className="rounded bg-muted px-2 py-0.5 text-[11px]">Tasks & Notes</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Core Features */}
        <section className="py-16 sm:py-20">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="mx-auto max-w-2xl text-center">
              <h2 className="font-serif text-3xl font-semibold tracking-tight">
                Designed for every stage of scholarly work
              </h2>
              <p className="mt-3 text-muted-foreground">
                Replace fragmented reference folders, unverified chat threads, and disconnected task
                lists with one coherent academic platform.
              </p>
            </div>
            <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {CORE_FEATURES.map((f) => {
                const Icon = f.icon;
                return (
                  <Card key={f.title} className="bg-card">
                    <CardHeader>
                      <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                        <Icon className="h-5 w-5" />
                      </div>
                      <CardTitle>{f.title}</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <p className="text-sm leading-relaxed text-muted-foreground">
                        {f.description}
                      </p>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          </div>
        </section>

        {/* Workflow */}
        <section className="border-y bg-muted/40 py-16 sm:py-20">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="max-w-2xl">
              <h2 className="font-serif text-3xl font-semibold tracking-tight">
                A transparent research workflow
              </h2>
              <p className="mt-2 text-muted-foreground">
                From initial topic exploration to structured project execution and proposal drafting.
              </p>
            </div>
            <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
              {WORKFLOW_STEPS.map((w) => (
                <div key={w.step} className="rounded-xl border bg-card p-5">
                  <span className="text-xs font-bold uppercase tracking-wider text-primary">
                    Step {w.step}
                  </span>
                  <h3 className="mt-2 text-base font-semibold">{w.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{w.detail}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Collaboration & Integrity */}
        <section className="py-16 sm:py-20">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 sm:px-6 lg:grid-cols-2">
            <div className="rounded-2xl border bg-card p-7">
              <Users className="h-6 w-6 text-primary" />
              <h3 className="mt-4 font-serif text-2xl font-semibold">
                Academic Collaboration Without Noise
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Find students, lecturers, and researchers working in aligned domains. Connection
                matching explains exact topic or skill overlaps, while private email addresses and
                unpublished projects remain protected.
              </p>
              <ul className="mt-5 space-y-2.5 text-sm">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                  Opt-in profile discoverability controls
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                  Explicit collaboration request and acceptance workflow
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                  Owner, Administrator, and Member project permissions
                </li>
              </ul>
            </div>

            <div className="rounded-2xl border bg-card p-7">
              <BookMarked className="h-6 w-6 text-primary" />
              <h3 className="mt-4 font-serif text-2xl font-semibold">
                Built Around Scientific Honesty
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-muted-foreground">
                Academic software must never invent references, fabricate statistics, or present
                probabilistic AI synthesis as established fact.
              </p>
              <ul className="mt-5 space-y-2.5 text-sm">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                  Explicit separation of paper-stated facts vs. AI interpretations
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                  Research gap suggestions always qualified and linked to source papers
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-primary" />
                  Full non-AI usability even when external LLM providers are unconfigured
                </li>
              </ul>
            </div>
          </div>
        </section>

        {/* Final CTA */}
        <section className="border-t bg-accent/35 py-14">
          <div className="mx-auto max-w-3xl px-4 text-center sm:px-6">
            <h2 className="font-serif text-3xl font-semibold tracking-tight">
              Ready to organize your next research project?
            </h2>
            <p className="mt-3 text-muted-foreground">
              Create your academic profile, search real literature registries, and build your
              personal reference library in minutes.
            </p>
            <div className="mt-7 flex justify-center gap-3">
              <Link href="/register">
                <Button size="lg">Create Free Account</Button>
              </Link>
              <Link href="/login">
                <Button size="lg" variant="outline">
                  Sign In
                </Button>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <PublicFooter />
    </div>
  );
}

