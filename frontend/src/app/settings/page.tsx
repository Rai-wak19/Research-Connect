"use client";

import React, { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Loader2, Moon, Save, Sun } from "lucide-react";
import { apiRequest, ApiError } from "@/lib/api";
import { parseCommaTags } from "@/lib/utils";
import type { HealthStatus } from "@/types/api";
import { useAuth } from "@/components/layout/auth-provider";
import { useTheme } from "@/components/layout/theme-provider";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function SettingsPage() {
  const { profile, refreshProfile } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const [fullName, setFullName] = useState("");
  const [institution, setInstitution] = useState("");
  const [department, setDepartment] = useState("");
  const [academicRole, setAcademicRole] = useState("Student");
  const [interests, setInterests] = useState("");
  const [specializations, setSpecializations] = useState("");
  const [skills, setSkills] = useState("");
  const [collabInterests, setCollabInterests] = useState("");
  const [bio, setBio] = useState("");
  const [discoverable, setDiscoverable] = useState(true);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  useEffect(() => {
    if (!profile) return;
    setFullName(profile.full_name);
    setInstitution(profile.institution || "");
    setDepartment(profile.department || "");
    setAcademicRole(profile.academic_role);
    setInterests(profile.research_interests.join(", "));
    setSpecializations(profile.areas_of_specialization.join(", "));
    setSkills(profile.academic_skills.join(", "));
    setCollabInterests(profile.collaboration_interests.join(", "));
    setBio(profile.bio || "");
    setDiscoverable(profile.discoverable);
  }, [profile]);

  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: () => apiRequest<HealthStatus>("/health", { requireAuth: false }),
  });

  const saveMutation = useMutation({
    mutationFn: () =>
      apiRequest("/profiles/me", {
        method: "PUT",
        body: JSON.stringify({
          full_name: fullName.trim(),
          institution: institution.trim() || null,
          department: department.trim() || null,
          academic_role: academicRole,
          research_interests: parseCommaTags(interests),
          areas_of_specialization: parseCommaTags(specializations),
          academic_skills: parseCommaTags(skills),
          collaboration_interests: parseCommaTags(collabInterests),
          bio: bio.trim() || null,
          discoverable,
        }),
      }),
    onSuccess: async () => {
      await refreshProfile();
      setFeedback({ type: "success", text: "Academic profile and privacy settings saved." });
    },
    onError: (err) => {
      setFeedback({
        type: "error",
        text: err instanceof ApiError ? err.detail : "Failed to save settings.",
      });
    },
  });

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <div>
          <h1 className="font-serif text-2xl font-semibold tracking-tight sm:text-3xl">
            Profile &amp; Workspace Settings
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage your academic details, collaborator discoverability, and appearance.
          </p>
        </div>

        {feedback && (
          <Alert variant={feedback.type === "error" ? "error" : "success"}>{feedback.text}</Alert>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Academic Profile</CardTitle>
            <CardDescription>
              Email ({profile?.email || "private"}) is never shown in public researcher discovery.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label>Full Name</Label>
                <Input value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>Academic Role</Label>
                <select
                  value={academicRole}
                  onChange={(e) => setAcademicRole(e.target.value)}
                  className="flex h-9 w-full rounded-md border border-input bg-background px-3 text-sm"
                >
                  {[
                    "Student",
                    "Undergraduate Researcher",
                    "Postgraduate Researcher",
                    "Lecturer",
                    "Academic Staff",
                    "Independent Researcher",
                  ].map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <Label>Institution</Label>
                <Input value={institution} onChange={(e) => setInstitution(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>Department</Label>
                <Input value={department} onChange={(e) => setDepartment(e.target.value)} />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label>Research Interests (comma-separated)</Label>
              <Input value={interests} onChange={(e) => setInterests(e.target.value)} />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label>Areas of Specialization</Label>
                <Input value={specializations} onChange={(e) => setSpecializations(e.target.value)} />
              </div>
              <div className="space-y-1.5">
                <Label>Academic Skills</Label>
                <Input value={skills} onChange={(e) => setSkills(e.target.value)} />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label>Collaboration Interests</Label>
              <Input value={collabInterests} onChange={(e) => setCollabInterests(e.target.value)} />
            </div>

            <div className="space-y-1.5">
              <Label>Biography</Label>
              <Textarea value={bio} onChange={(e) => setBio(e.target.value)} />
            </div>

            <label className="flex items-center gap-2.5 rounded-lg border bg-muted/40 p-3 text-sm">
              <input
                type="checkbox"
                checked={discoverable}
                onChange={(e) => setDiscoverable(e.target.checked)}
              />
              <span>Show my profile in Researcher Discovery (email stays private)</span>
            </label>

            <Button onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
              {saveMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Save className="h-4 w-4" />
              )}
              Save Profile Changes
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Appearance &amp; System Status</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            <div className="flex items-center justify-between">
              <span>Color Theme ({theme})</span>
              <Button variant="outline" size="sm" onClick={toggleTheme}>
                {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
                Switch to {theme === "dark" ? "Light" : "Dark"} Mode
              </Button>
            </div>
            {health && (
              <div className="flex flex-wrap gap-2 border-t pt-3">
                <Badge variant={health.database === "ok" ? "success" : "destructive"}>
                  Database: {health.database}
                </Badge>
                <Badge variant={health.ai_capabilities.llm_configured ? "success" : "warning"}>
                  LLM: {health.ai_capabilities.llm_configured ? health.ai_capabilities.llm_provider : "Unconfigured"}
                </Badge>
                <Badge variant={health.ai_capabilities.embedding_configured ? "success" : "warning"}>
                  Embeddings: {health.ai_capabilities.embedding_configured ? health.ai_capabilities.embedding_provider : "Keyword/TF-IDF fallback"}
                </Badge>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
}

