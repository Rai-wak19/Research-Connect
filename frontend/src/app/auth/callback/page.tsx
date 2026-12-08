"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Compass } from "lucide-react";
import { getSupabaseBrowserClient } from "@/lib/supabase";
import { Alert } from "@/components/ui/alert";

function CallbackHandler() {
  const router = useRouter();
  const params = useSearchParams();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const run = async () => {
      const supabase = getSupabaseBrowserClient();
      if (!supabase) {
        setError("Supabase Auth is not configured.");
        return;
      }
      const code = params.get("code");
      const nextParam = params.get("next") || "/dashboard";
      const safeNext = nextParam.startsWith("/") && !nextParam.startsWith("//") ? nextParam : "/dashboard";

      if (code) {
        const { error: exchErr } = await supabase.auth.exchangeCodeForSession(code);
        if (exchErr) {
          setError(exchErr.message);
          return;
        }
      }
      router.replace(safeNext);
    };
    run();
  }, [params, router]);

  if (error) {
    return (
      <div className="mx-auto max-w-md pt-20">
        <Alert variant="error" title="Authentication callback error">
          {error}
        </Alert>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Compass className="h-5 w-5 animate-spin text-primary" />
        Completing authentication...
      </div>
    </div>
  );
}

export default function AuthCallbackPage() {
  return (
    <Suspense fallback={<div className="py-20 text-center text-sm">Loading...</div>}>
      <CallbackHandler />
    </Suspense>
  );
}
