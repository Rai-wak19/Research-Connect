export type AcademicRole =
  | "Student"
  | "Undergraduate Researcher"
  | "Postgraduate Researcher"
  | "Lecturer"
  | "Academic Staff"
  | "Independent Researcher";

export interface Profile {
  id: string;
  email?: string | null;
  full_name: string;
  avatar_url?: string | null;
  institution?: string | null;
  department?: string | null;
  academic_role: AcademicRole | string;
  areas_of_specialization: string[];
  bio?: string | null;
  academic_skills: string[];
  collaboration_interests: string[];
  discoverable: boolean;
  onboarding_completed: boolean;
  research_interests: string[];
  created_at: string;
  updated_at: string;
}

export interface PublicProfile {
  id: string;
  full_name: string;
  avatar_url?: string | null;
  institution?: string | null;
  department?: string | null;
  academic_role: string;
  areas_of_specialization: string[];
  bio?: string | null;
  academic_skills: string[];
  collaboration_interests: string[];
  research_interests: string[];
  public_projects_count: number;
  match_score?: number | null;
  match_reason?: string | null;
  connection_status?: "none" | "connected" | "pending_sent" | "pending_received" | null;
}

export interface PaperAuthor {
  author_name: string;
  external_author_id?: string | null;
  orcid?: string | null;
  institution?: string | null;
  position: number;
}

export interface Paper {
  id: string;
  external_id: string;
  source: string;
  doi?: string | null;
  title: string;
  abstract?: string | null;
  publication_year?: number | null;
  publication_date?: string | null;
  venue?: string | null;
  publication_type?: string | null;
  fields_of_study: string[];
  citation_count: number;
  is_open_access: boolean;
  open_access_url?: string | null;
  source_url?: string | null;
  referenced_dois: string[];
  authors: PaperAuthor[];
  is_saved: boolean;
  similarity_score?: number | null;
}

export interface PaperSearchResponse {
  query: string;
  search_mode: string;
  semantic_available: boolean;
  notice?: string | null;
  total: number;
  page: number;
  limit: number;
  sources_queried: string[];
  results: Paper[];
}

export interface CitationExport {
  paper_id: string;
  format: "apa" | "ieee" | "bibtex";
  citation: string;
  missing_fields: string[];
}

export interface PaperCollection {
  id: string;
  name: string;
  description?: string | null;
  color: string;
  paper_count: number;
  papers: Paper[];
  created_at: string;
  updated_at: string;
}

export interface Recommendation {
  paper: Paper;
  score: number;
  reason: string;
  signal_type: string;
}

export interface UploadedDocument {
  id: string;
  paper_id?: string | null;
  title: string;
  filename: string;
  file_size_bytes: number;
  page_count: number;
  extraction_status: "pending" | "extracted" | "needs_ocr" | "failed";
  extraction_message?: string | null;
  is_private: boolean;
  embeddings_generated: boolean;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface PaperAnalysis {
  id: string;
  document_id?: string | null;
  paper_id?: string | null;
  provider_used: string;
  model_used: string;
  short_summary?: string | null;
  detailed_summary?: string | null;
  research_problem?: string | null;
  research_objectives: string[];
  methodology?: string | null;
  dataset_info?: string | null;
  main_findings: string[];
  contributions: string[];
  limitations: string[];
  future_directions: string[];
  keywords: string[];
  paper_stated_facts: string[];
  ai_interpretations: string[];
  created_at: string;
}

export interface CitationReference {
  chunk_id: string;
  page_number: number;
  section_title?: string | null;
  excerpt: string;
  relevance_score: number;
}

export interface DocumentQuestion {
  id: string;
  document_id: string;
  question: string;
  answer: string;
  citations: CitationReference[];
  provider_used: string;
  model_used: string;
  created_at: string;
}

export interface GapDirection {
  direction: string;
  explanation: string;
  supporting_papers: Array<{
    id: string;
    title: string;
    year?: number | null;
    doi?: string | null;
    source_url?: string | null;
    authors?: string[];
  }>;
  evidence_from_literature: string;
  relevant_limitations: string[];
  suggested_research_question: string;
  potential_methodology: string;
  evidence_strength: string;
}

export interface ResearchGapRun {
  id: string;
  topic: string;
  disclaimer: string;
  papers_analyzed_count: number;
  recurring_themes: string[];
  common_methodologies: string[];
  frequently_studied_problems: string[];
  stated_limitations: string[];
  potential_gaps: GapDirection[];
  recommended_papers: Array<{
    id: string;
    title: string;
    year?: number | null;
    doi?: string | null;
    source_url?: string | null;
  }>;
  provider_used: string;
  model_used: string;
  created_at: string;
}

export interface GraphNode {
  id: string;
  label: string;
  node_type: "paper" | "author" | "topic" | "institution";
  metadata: Record<string, unknown>;
}

export interface GraphEdge {
  source: string;
  target: string;
  relationship: string;
  is_inferred: boolean;
}

export interface KnowledgeGraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  stats: {
    total_nodes: number;
    total_edges: number;
    papers_count: number;
    authors_count: number;
    topics_count: number;
    institutions_count: number;
  };
}

export interface CollaborationRequest {
  id: string;
  sender_id: string;
  receiver_id: string;
  sender_name: string;
  sender_role: string;
  sender_institution?: string | null;
  receiver_name: string;
  receiver_role: string;
  receiver_institution?: string | null;
  message?: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ResearchProject {
  id: string;
  owner_id: string;
  title: string;
  description?: string | null;
  research_topic: string;
  objectives?: string | null;
  visibility: "private" | "collaborators" | "public";
  status: "active" | "completed" | "archived";
  start_date?: string | null;
  expected_completion_date?: string | null;
  my_role?: string | null;
  members_count: number;
  tasks_total: number;
  tasks_completed: number;
  papers_count: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectMember {
  id: string;
  user_id: string;
  full_name: string;
  academic_role: string;
  institution?: string | null;
  role: string;
  joined_at: string;
}

export interface ProjectTask {
  id: string;
  project_id: string;
  title: string;
  description?: string | null;
  status: "todo" | "in_progress" | "completed";
  priority: "low" | "medium" | "high";
  assigned_to?: string | null;
  assignee_name?: string | null;
  due_date?: string | null;
  is_milestone: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProjectComment {
  id: string;
  project_id: string;
  author_id: string;
  author_name: string;
  content: string;
  created_at: string;
}

export interface ProjectDetail extends ResearchProject {
  members: ProjectMember[];
  tasks: ProjectTask[];
  comments: ProjectComment[];
  papers: Paper[];
}

export interface ResearchNote {
  id: string;
  paper_id?: string | null;
  paper_title?: string | null;
  project_id?: string | null;
  title: string;
  content: string;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface ProposalDraft {
  id: string;
  project_id?: string | null;
  research_topic: string;
  research_problem: string;
  research_objectives: string;
  research_field: string;
  preferred_methodology?: string | null;
  proposed_title: string;
  background: string;
  problem_statement: string;
  objectives_section: string;
  research_questions: string[];
  methodology_section: string;
  expected_contributions: string;
  preliminary_references: Array<{
    paper_id?: string;
    title: string;
    authors?: string;
    year?: number | null;
    venue?: string | null;
    doi?: string | null;
    source_url?: string | null;
  }>;
  provider_used: string;
  model_used: string;
  is_ai_generated: boolean;
  review_notice: string;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: string;
  event_type: string;
  title: string;
  message: string;
  link?: string | null;
  is_read: boolean;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface NotificationList {
  unread_count: number;
  items: NotificationItem[];
}

export interface DashboardOverview {
  profile: Profile;
  counts: {
    saved_papers: number;
    active_projects: number;
    pending_requests: number;
    viewed_papers: number;
  };
  recently_viewed: Paper[];
  recently_saved: Paper[];
  recommended_papers: Recommendation[];
  suggested_researchers: PublicProfile[];
  active_projects: ResearchProject[];
  recent_collaboration: CollaborationRequest[];
  recent_activities: Array<{
    id: string;
    action: string;
    summary: string;
    created_at: string;
  }>;
  activity_series: Array<{ date: string; actions: number }>;
}

export interface HealthStatus {
  status: string;
  app_name: string;
  environment: string;
  database: string;
  ai_capabilities: {
    llm_configured: boolean;
    llm_provider: string;
    embedding_configured: boolean;
    embedding_provider: string;
  };
}

