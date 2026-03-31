import {
  IntegrationSettings,
  JiraEmployee,
  JiraProjectRecord,
  Project,
  SessionCreateRequest,
  SessionState,
} from "types/session";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!response.ok) {
    const errorPayload = await response.json().catch(() => ({}));
    const message = errorPayload?.message ?? `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export async function getProjects(): Promise<Project[]> {
  return request<Project[]>("/projects");
}

export async function createSession(payload: SessionCreateRequest): Promise<{ session_id: string; status: string }> {
  return request<{ session_id: string; status: string }>("/sessions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function analyzeSession(sessionId: string): Promise<{ session_id: string; status: string }> {
  return request<{ session_id: string; status: string }>(`/sessions/${sessionId}/analyze`, {
    method: "POST",
  });
}

export async function getSession(sessionId: string): Promise<SessionState> {
  return request<SessionState>(`/sessions/${sessionId}`);
}

export async function confirmSession(
  sessionId: string,
  payload: {
    create_jira_issues: boolean;
    create_follow_up_meeting: boolean;
    decision_resolutions: Array<{
      decision_id: string;
      selected_option_id: string | null;
      custom_value: string | null;
    }>;
  },
): Promise<SessionState> {
  return request<SessionState>(`/sessions/${sessionId}/confirm`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getIntegrationSettings(): Promise<IntegrationSettings> {
  return request<IntegrationSettings>("/settings");
}

export async function updateIntegrationTokens(payload: {
  jira_base_url: string | null;
  jira_token: string | null;
  google_calendar_token: string | null;
}): Promise<IntegrationSettings> {
  return request<IntegrationSettings>("/settings/tokens", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function syncJiraDirectory(): Promise<{ employees_synced: number; projects_synced: number }> {
  return request<{ employees_synced: number; projects_synced: number }>("/settings/sync/jira", {
    method: "POST",
  });
}

export async function getEmployees(): Promise<JiraEmployee[]> {
  return request<JiraEmployee[]>("/settings/employees");
}

export async function addEmployee(payload: {
  account_id: string;
  display_name: string;
  email: string | null;
  active: boolean;
}): Promise<JiraEmployee> {
  return request<JiraEmployee>("/settings/employees", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function deleteEmployee(accountId: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(`/settings/employees/${accountId}`, { method: "DELETE" });
}

export async function getJiraProjects(): Promise<JiraProjectRecord[]> {
  return request<JiraProjectRecord[]>("/settings/projects");
}

export async function addJiraProject(payload: {
  project_id: string;
  project_key: string;
  name: string;
  description: string;
}): Promise<JiraProjectRecord> {
  return request<JiraProjectRecord>("/settings/projects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function deleteJiraProject(projectId: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(`/settings/projects/${projectId}`, { method: "DELETE" });
}
