import { PublicNavbar } from "@/components/layout/public-navbar";
import { PublicFooter } from "@/components/layout/public-footer";

export default function AboutPage() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <PublicNavbar />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-14 sm:px-6">
        <h1 className="font-serif text-4xl font-semibold tracking-tight">
          About ResearchConnect AI
        </h1>
        <div className="mt-6 space-y-5 text-base leading-relaxed text-muted-foreground">
          <p>
            Academic research frequently fragments across disconnected browser tabs, PDF folders,
            citation managers, and messaging apps. Students and early-career researchers often spend
            weeks orienting themselves in a new domain before identifying concrete, verifiable
            questions.
          </p>
          <p>
            ResearchConnect AI was designed to unify literature discovery, document comprehension,
            potential research direction exploration, and team project coordination in a single,
            transparent academic workspace.
          </p>
          <h2 className="pt-4 font-serif text-2xl font-semibold text-foreground">
            Core Principles
          </h2>
          <ul className="list-disc space-y-2 pl-5">
            <li>
              <strong className="text-foreground">Verifiable Sources:</strong> Metadata comes from
              official scholarly registries (OpenAlex, Crossref, Semantic Scholar).
            </li>
            <li>
              <strong className="text-foreground">Grounded AI Assistance:</strong> Language models
              are never permitted to invent citations, datasets, or empirical results.
            </li>
            <li>
              <strong className="text-foreground">Privacy by Default:</strong> Uploaded PDFs and
              private research projects are accessible only to authorized owners and members.
            </li>
          </ul>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}

