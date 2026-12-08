import { PublicNavbar } from "@/components/layout/public-navbar";
import { PublicFooter } from "@/components/layout/public-footer";

export default function PrivacyPage() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <PublicNavbar />
      <main className="mx-auto w-full max-w-3xl flex-1 space-y-5 px-4 py-14 text-sm leading-relaxed text-muted-foreground sm:px-6">
        <h1 className="font-serif text-4xl font-semibold text-foreground">Privacy Policy</h1>
        <p>
          ResearchConnect AI processes your account information, academic profile, saved papers,
          notes, uploaded PDFs, and project records strictly to provide the research workspace.
        </p>
        <h2 className="pt-2 text-lg font-semibold text-foreground">1. Private Data Controls</h2>
        <p>
          Your email address is never shown on public researcher discovery listings. Uploaded PDFs
          are stored privately by default and accessible only to you. Research projects default to
          private visibility unless you explicitly share them with collaborators or publicly.
        </p>
        <h2 className="pt-2 text-lg font-semibold text-foreground">2. External Academic & AI Services</h2>
        <p>
          Literature searches query public registries (OpenAlex, Crossref, Semantic Scholar). When
          an external AI provider is configured by the operator, only the document excerpts or
          prompts needed to fulfill your requested analysis are transmitted.
        </p>
      </main>
      <PublicFooter />
    </div>
  );
}

