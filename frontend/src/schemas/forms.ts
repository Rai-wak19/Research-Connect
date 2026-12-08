import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email("Please enter a valid academic or personal email address."),
  password: z.string().min(6, "Password must be at least 6 characters."),
});

export const registerSchema = z
  .object({
    fullName: z.string().min(2, "Full name must be at least 2 characters.").max(120),
    email: z.string().email("Please enter a valid email address."),
    password: z.string().min(8, "Password must be at least 8 characters."),
    confirmPassword: z.string(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match.",
    path: ["confirmPassword"],
  });

export const forgotPasswordSchema = z.object({
  email: z.string().email("Please enter a valid email address."),
});

export const onboardingSchema = z.object({
  full_name: z.string().min(2, "Full name is required."),
  institution: z.string().optional(),
  department: z.string().optional(),
  academic_role: z.enum([
    "Student",
    "Undergraduate Researcher",
    "Postgraduate Researcher",
    "Lecturer",
    "Academic Staff",
    "Independent Researcher",
  ]),
  research_interests_text: z.string().min(2, "Add at least one research interest (comma-separated)."),
  areas_of_specialization_text: z.string().optional(),
  academic_skills_text: z.string().optional(),
  collaboration_interests_text: z.string().optional(),
  bio: z.string().max(3000).optional(),
  discoverable: z.boolean().default(true),
});

export const projectCreateSchema = z.object({
  title: z.string().min(2, "Project title must be at least 2 characters.").max(300),
  research_topic: z.string().min(2, "Research topic is required.").max(300),
  description: z.string().max(3000).optional(),
  objectives: z.string().max(3000).optional(),
  visibility: z.enum(["private", "collaborators", "public"]).default("private"),
  start_date: z.string().optional(),
  expected_completion_date: z.string().optional(),
});

export const proposalSchema = z.object({
  research_topic: z.string().min(3, "Enter a research topic."),
  research_field: z.string().min(2, "Enter an academic field."),
  research_problem: z.string().min(5, "Describe the research problem."),
  research_objectives: z.string().min(5, "State your research objectives."),
  preferred_methodology: z.string().optional(),
});

