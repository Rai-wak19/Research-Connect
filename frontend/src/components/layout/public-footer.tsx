import React from "react";
import Link from "next/link";
import { BookOpenCheck } from "lucide-react";

export function PublicFooter() {
  return (
    <footer className="border-t bg-card/60">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          <div className="space-y-3">
            <div className="flex items-center gap-2 font-semibold">
              <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
                <BookOpenCheck className="h-4 w-4" />
              </div>
              <span>ResearchConnect AI</span>
            </div>
            <p className="text-sm leading-relaxed text-muted-foreground">
              An academic research discovery, grounded literature analysis, and collaboration workspace
              for university scholars.
            </p>
          </div>

          <div>
            <h4 className="mb-3 text-sm font-semibold">Platform</h4>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><Link href="/features" className="hover:text-foreground">Features</Link></li>
              <li><Link href="/search" className="hover:text-foreground">Paper Discovery</Link></li>
              <li><Link href="/analyzer" className="hover:text-foreground">PDF Analyzer</Link></li>
              <li><Link href="/research-gaps" className="hover:text-foreground">Gap Discovery</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="mb-3 text-sm font-semibold">Organization</h4>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li><Link href="/about" className="hover:text-foreground">About</Link></li>
              <li><Link href="/contact" className="hover:text-foreground">Contact</Link></li>
              <li><Link href="/privacy" className="hover:text-foreground">Privacy Policy</Link></li>
              <li><Link href="/terms" className="hover:text-foreground">Terms of Service</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="mb-3 text-sm font-semibold">Academic Standards</h4>
            <p className="text-sm leading-relaxed text-muted-foreground">
              Powered by open academic metadata from OpenAlex, Crossref, and Semantic Scholar. AI outputs
              are strictly separated from source facts for independent verification.
            </p>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-center justify-between gap-4 border-t pt-6 text-xs text-muted-foreground sm:flex-row">
          <p>© {new Date().getFullYear()} ResearchConnect AI. Built for academic research workflows.</p>
          <div className="flex gap-4">
            <Link href="/privacy" className="hover:text-foreground">Privacy</Link>
            <Link href="/terms" className="hover:text-foreground">Terms</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}

