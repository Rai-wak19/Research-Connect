"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { BookOpenCheck, Compass, Loader2 } from "lucide-react";
import { z } from "zod";
import { onboardingSchema } from "@/schemas/forms";
import { apiRequest, ApiError } from "@/lib/api";
import { parseCommaTags } from "@/lib/utils";
import { useAuth } from "@/components/layout/auth-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

type OnboardingForm = z.infer<typeof onboardingSchema>;

const ACADEMIC_ROLES = [
  "Student",
  "Undergraduate Researcher",
  "Postgraduate Researcher",
  "Lecturer",
  "Academic Staff",
  "Independent Researcher",
] as const;

export default function OnboardingPage() {
  const router = useRouter();
  const { user, profile, refreshProfile, session, loading } = useAuth();
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm<OnboardingForm>({
    resolver: zodResolver(onboardingSchema),
    defaultValues: {
      full_name: "",
      academic_role: "Student",
      discoverable: true,
    },
  });

  useEffect(() => {
    const fallbackName =
      profile?.full_name ||
      (typeof user?.user_metadata?.full_name === "string" ? user.user_metadata.full_name : "");
    if (fallbackName && !getValues("full_name")) {
      setValue("full_name", fallbackName);
    }
  }, [profile, user, setValue, getValues]);

  if (loading || !session) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <Compass className="h-5 w-5 animate-spin text-primary" />
          <span>Loading your academic profile...</span>
        </div>
      </div>
    );
  }

  const onSubmit = async (values: OnboardingForm) => {
    setErrorMsg(null);
    try {
      await apiRequest("/profiles/me/onboarding", {
        method: "POST",
        body: JSON.stringify({
          full_name: values.full_name,
          institution: values.institution || null,
          department: values.department || null,
          academic_role: values.academic_role,
          research_interests: parseCommaTags(values.research_interests_text),
          areas_of_specialization: parseCommaTags(values.areas_of_specialization_text || ""),
          academic_skills: parseCommaTags(values.academic_skills_text || ""),
          collaboration_interests: parseCommaTags(values.collaboration_interests_text || ""),
          bio: values.bio || null,
          discoverable: values.discoverable,
        }),
      });
      await refreshProfile();
      router.push("/dashboard");
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.detail : "Failed to save onboarding profile.");
    }
  };

  return (
    <div className="min-h-screen bg-background px-4 py-10">
      <div className="mx-auto max-w-2xl">
        <div className="mb-6 flex items-center gap-2 font-semibold">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <BookOpenCheck className="h-4 w-4" />
          </div>
          <span>ResearchConnect AI</span>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-2xl font-serif">Set up your academic profile</CardTitle>
            <CardDescription>
              This information powers personalized paper recommendations and optional collaborator
              matching. Your email address remains private.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {errorMsg && (
              <Alert variant="error" className="mb-4">
                {errorMsg}
              </Alert>
            )}
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="full_name">Full Name *</Label>
                  <Input id="full_name" placeholder="Jane Doe" {...register("full_name")} />
                  {errors.full_name && (
                    <p className="text-xs text-destructive">{errors.full_name.message}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="academic_role">Academic Role *</Label>
                  <select
                    id="academic_role"
                    {...register("academic_role")}
                    className="flex h-9 w-full rounded-md border border-input bg-background px-3 py-1 text-sm shadow-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    {ACADEMIC_ROLES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="institution">University / Institution</Label>
                  <Input
                    id="institution"
                    placeholder="e.g., University of Ghana"
                    {...register("institution")}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="department">Department</Label>
                  <Input
                    id="department"
                    placeholder="e.g., Computer Science"
                    {...register("department")}
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="research_interests_text">
                  Research Interests * (comma-separated)
                </Label>
                <Input
                  id="research_interests_text"
                  placeholder="Machine Learning, Precision Agriculture, Computer Vision"
                  {...register("research_interests_text")}
                />
                {errors.research_interests_text && (
                  <p className="text-xs text-destructive">
                    {errors.research_interests_text.message}
                  </p>
                )}
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="areas_of_specialization_text">Areas of Specialization</Label>
                  <Input
                    id="areas_of_specialization_text"
                    placeholder="Medical Imaging, NLP"
                    {...register("areas_of_specialization_text")}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="academic_skills_text">Academic & Technical Skills</Label>
                  <Input
                    id="academic_skills_text"
                    placeholder="Python, Qualitative Coding, R"
                    {...register("academic_skills_text")}
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="collaboration_interests_text">Preferred Collaboration Interests</Label>
                <Input
                  id="collaboration_interests_text"
                  placeholder="Co-authoring papers, Dataset annotation, Grant proposals"
                  {...register("collaboration_interests_text")}
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="bio">Short Academic Biography</Label>
                <Textarea
                  id="bio"
                  placeholder="Summarize your current research focus and methodology background..."
                  {...register("bio")}
                />
              </div>

              <label className="flex items-center gap-2.5 rounded-lg border bg-muted/40 p-3 text-sm">
                <input type="checkbox" {...register("discoverable")} className="h-4 w-4" />
                <span>
                  Allow other authenticated researchers to discover my public academic profile (email
                  remains hidden)
                </span>
              </label>

              <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
                {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
                Save Profile & Enter Workspace
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

