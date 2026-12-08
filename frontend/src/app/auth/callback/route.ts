import { NextResponse, type NextRequest } from "next/server";
import type { EmailOtpType } from "@supabase/supabase-js";
import { createSupabaseServerClient } from "@/lib/supabase-server";

const ALLOWED_OTP_TYPES = new Set<EmailOtpType>([
  "signup",
  "invite",
  "magiclink",
  "recovery",
  "email_change",
  "email",
]);

function getSafeRedirectOrigin(request: NextRequest): string {
  const configuredSiteUrl = process.env.NEXT_PUBLIC_SITE_URL?.trim().replace(/\/+$/, "");
  if (configuredSiteUrl) {
    return configuredSiteUrl;
  }

  const { origin } = new URL(request.url);
  const forwardedHost = request.headers.get("x-forwarded-host");
  const forwardedProto = request.headers.get("x-forwarded-proto") || "https";
  const isLocalEnv = process.env.NODE_ENV === "development";

  if (!isLocalEnv && forwardedHost) {
    return `${forwardedProto}://${forwardedHost}`;
  }
  return origin;
}

function getSafeNextPath(rawNext: string | null): string {
  if (rawNext && rawNext.startsWith("/") && !rawNext.startsWith("//")) {
    return rawNext;
  }
  return "/dashboard";
}

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const origin = getSafeRedirectOrigin(request);
  const safeNext = getSafeNextPath(searchParams.get("next"));

  const errorParam = searchParams.get("error_description") || searchParams.get("error");
  if (errorParam) {
    const loginUrl = new URL("/login", origin);
    loginUrl.searchParams.set("auth_error", errorParam);
    return NextResponse.redirect(loginUrl);
  }

  const supabase = await createSupabaseServerClient();
  if (!supabase) {
    const loginUrl = new URL("/login", origin);
    loginUrl.searchParams.set("auth_error", "Supabase Auth is not configured.");
    return NextResponse.redirect(loginUrl);
  }

  // 1. Cross-browser / cross-device OTP token_hash verification (recommended for email confirmation links)
  const tokenHash = searchParams.get("token_hash");
  const otpType = searchParams.get("type") as EmailOtpType | null;
  if (tokenHash && otpType && ALLOWED_OTP_TYPES.has(otpType)) {
    const { error } = await supabase.auth.verifyOtp({
      type: otpType,
      token_hash: tokenHash,
    });

    if (!error) {
      return NextResponse.redirect(`${origin}${safeNext}`);
    }

    const loginUrl = new URL("/login", origin);
    loginUrl.searchParams.set("auth_error", error.message);
    return NextResponse.redirect(loginUrl);
  }

  // 2. Standard PKCE authorization code exchange (single server-side exchange using request cookies)
  const code = searchParams.get("code");
  if (code) {
    const { error } = await supabase.auth.exchangeCodeForSession(code);

    if (!error) {
      return NextResponse.redirect(`${origin}${safeNext}`);
    }

    const msg = (error.message || "").toLowerCase();
    const loginUrl = new URL("/login", origin);
    if (msg.includes("code verifier")) {
      // Link was opened in a different browser/device or cookies were cleared after Supabase verified the email.
      loginUrl.searchParams.set("notice", "pkce_cross_browser");
    } else {
      loginUrl.searchParams.set("auth_error", error.message);
    }
    return NextResponse.redirect(loginUrl);
  }

  // 3. No code or token_hash present: check if a valid session already exists before failing
  const { data: sessionData } = await supabase.auth.getSession();
  if (sessionData.session) {
    return NextResponse.redirect(`${origin}${safeNext}`);
  }

  const loginUrl = new URL("/login", origin);
  loginUrl.searchParams.set(
    "auth_error",
    "Verification link is missing an authorization code or has expired. Please sign in or request a new link."
  );
  return NextResponse.redirect(loginUrl);
}
