export type SessionStatus =
  | "created"
  | "validating"
  | "retrieving_context"
  | "analyzing"
  | "awaiting_review"
  | "awaiting_confirmation"
  | "executing_tools"
  | "completed"
  | "failed";

export interface Participant {
  name: string;
  email: string | null;
  role: string | null;
  jira_account_id?: string | null;
}

export interface SessionCreateRequest {
  project_id: string;
  meeting_title: string;
  meeting_date: string;
  participants: Participant[];
  transcript: string;
  processing_mode: "per_message" | "with_history";
  history_limit: number;
  history_session_ids: string[];
}

export interface ActionItem {
  title: string;
  description: string;
  assignee_name: string | null;
  assignee_email: string | null;
  due_date: string | null;
  priority: "Low" | "Medium" | "High" | "Critical";
  issue_type: "Task" | "Story" | "Bug" | "Spike" | "Sub-task";
  labels: string[];
  confidence: number;
}

export interface FollowUpMeeting {
  required: boolean;
  reason: string;
  title: string;
  participants: string[];
  duration_minutes: number;
  suggested_date_from: string | null;
  suggested_date_to: string | null;
  confidence: number;
}

export interface AnalysisResult {
  meeting_summary: string;
  decisions: string[];
  action_items: ActionItem[];
  blockers: string[];
  open_questions: string[];
  follow_up_meeting: FollowUpMeeting;
  global_confidence: number;
}

export interface BranchTraceEntry {
  step: string;
  state: string;
  decision: string;
  reason: string;
  input_snapshot: Record<string, unknown>;
  timestamp: string;
}

export interface ProposedJiraIssue {
  title: string;
  description: string;
  assignee: string | null;
  due_date: string | null;
  priority: string;
  issue_type: string;
  labels: string[];
  duplicate_candidate: boolean;
  duplicate_reason: string | null;
  duplicate_issue_key: string | null;
  duplicate_issue_url: string | null;
}

export interface DuplicateCandidate {
  action_item_title: string;
  issue_key: string;
  issue_url: string;
  reason: string;
}

export interface ProposedFollowUpEvent {
  required: boolean;
  title: string | null;
  description: string | null;
  participants: string[];
  duration_minutes: number | null;
  start_at: string | null;
  end_at: string | null;
  location: string | null;
  reason: string | null;
}

export interface ToolExecutionResult {
  tool_name: string;
  status: string;
  payload: Record<string, unknown>;
  error: string | null;
  timestamp: string;
}

export interface HumanDecisionOption {
  option_id: string;
  label: string;
  value: string;
}

export interface HumanDecisionRequest {
  decision_id: string;
  kind: string;
  message: string;
  options: HumanDecisionOption[];
  allow_custom_input: boolean;
  required: boolean;
  context: Record<string, unknown>;
}

export interface HumanDecisionResolution {
  decision_id: string;
  selected_option_id: string | null;
  custom_value: string | null;
}

export interface SessionState {
  session_id: string;
  project_id: string;
  meeting_title: string;
  meeting_date: string;
  participants: Participant[];
  transcript: string;
  processing_mode: "per_message" | "with_history";
  history_limit: number;
  history_session_ids: string[];
  status: SessionStatus;
  security_flags: Array<{ code: string; message: string; severity: string }>;
  retrieved_context: Array<{ chunk_id: string; source: string; project_id: string; score: number; text: string }>;
  history_context: Array<{
    session_id: string;
    meeting_title: string;
    meeting_date: string;
    status: string;
    updated_at: string;
    summary: string;
    decisions: string[];
    action_items_count: number;
  }>;
  message_analysis: Array<{
    message_index: number;
    message_text: string;
    summary: string;
    decisions_count: number;
    action_items_count: number;
    follow_up_required: boolean;
    confidence: number;
  }>;
  analysis_result: AnalysisResult | null;
  branch_trace: BranchTraceEntry[];
  proposed_jira_issues: ProposedJiraIssue[];
  duplicate_candidates: DuplicateCandidate[];
  proposed_follow_up_event: ProposedFollowUpEvent | null;
  human_decision_requests: HumanDecisionRequest[];
  human_decision_resolutions: HumanDecisionResolution[];
  tool_execution_results: ToolExecutionResult[];
  errors: Array<Record<string, unknown>>;
  logs: Array<{ timestamp: string; level: string; message: string; payload: Record<string, unknown> }>;
}

export interface Project {
  project_id: string;
  name: string;
  description: string;
}

export interface IntegrationSettings {
  jira_base_url: string | null;
  jira_token_configured: boolean;
  google_calendar_token_configured: boolean;
  llm_enabled: boolean;
  llm_provider: string;
  llm_model: string;
  llm_base_url: string | null;
  llm_api_key_configured: boolean;
  llm_temperature: number;
  llm_max_tokens: number;
  llm_timeout_seconds: number;
  llm_max_retries: number;
  llm_fallback_to_rule_based: boolean;
  updated_at: string;
}

export interface JiraEmployee {
  account_id: string;
  display_name: string;
  email: string | null;
  active: boolean;
}

export interface JiraProjectRecord {
  project_id: string;
  project_key: string;
  name: string;
  description: string;
}
