import { PublicNavbar } from "@/components/layout/public-navbar";
import { PublicFooter } from "@/components/layout/public-footer";

export default function TermsPage() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <PublicNavbar />
      <main className="mx-auto w-full max-w-3xl flex-1 space-y-5 px-4 py-14 text-sm leading-relaxed text-muted-foreground sm:px-6">
        <h1 className="font-serif text-4xl font-semibold text-foreground">Terms of Service</h1>
        <p>
          By using ResearchConnect AI, you agree to upload only research documents for which you
          hold legal permission or open-access rights, and to comply with your institution&apos;s
          academic integrity guidelines.
        </p>
        <h2 className="pt-2 text-lg font-semibold text-foreground">1. AI-Assisted Outputs</h2>
        <p>
          Summaries, Q&amp;A responses, research gap suggestions, and proposal drafts are assistive
          tools requiring independent human scholarly verification. They must not be cited as
          primary scientific proof.
        </p>
        <h2 className="pt-2 text-lg font-semibold text-foreground">2. Respectful Collaboration</h2>
        <p>
          Researchers agree to use collaboration invitations and shared project spaces responsibly
          and respectfully.
        </p>
      </main>
      <PublicFooter />
    </div>
  );
}

