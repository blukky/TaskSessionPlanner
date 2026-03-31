import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  addEmployee,
  addJiraProject,
  deleteEmployee,
  deleteJiraProject,
  getEmployees,
  getIntegrationSettings,
  getJiraProjects,
  syncJiraDirectory,
  updateIntegrationTokens,
} from "api/client";
import { IntegrationSettings, JiraEmployee, JiraProjectRecord } from "types/session";

export function SettingsPage() {
  const [settings, setSettings] = useState<IntegrationSettings | null>(null);
  const [employees, setEmployees] = useState<JiraEmployee[]>([]);
  const [projects, setProjects] = useState<JiraProjectRecord[]>([]);
  const [jiraToken, setJiraToken] = useState("");
  const [googleToken, setGoogleToken] = useState("");
  const [jiraBaseUrl, setJiraBaseUrl] = useState("");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [employeeForm, setEmployeeForm] = useState({
    account_id: "",
    display_name: "",
    email: "",
  });
  const [projectForm, setProjectForm] = useState({
    project_id: "",
    project_key: "",
    name: "",
    description: "",
  });

  const load = async () => {
    setLoading(true);
    try {
      const [settingsData, employeesData, projectsData] = await Promise.all([
        getIntegrationSettings(),
        getEmployees(),
        getJiraProjects(),
      ]);
      setSettings(settingsData);
      setJiraBaseUrl(settingsData.jira_base_url ?? "");
      setEmployees(employeesData);
      setProjects(projectsData);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveTokens = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const updated = await updateIntegrationTokens({
        jira_base_url: jiraBaseUrl.trim().length > 0 ? jiraBaseUrl.trim() : null,
        jira_token: jiraToken.trim().length > 0 ? jiraToken.trim() : null,
        google_calendar_token: googleToken.trim().length > 0 ? googleToken.trim() : null,
      });
      setSettings(updated);
      setJiraToken("");
      setGoogleToken("");
      setMessage("Tokens updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update tokens");
    }
  };

  const sync = async () => {
    setSyncing(true);
    setError(null);
    setMessage(null);
    try {
      const result = await syncJiraDirectory();
      setMessage(
        `Synced ${result.employees_synced} employees and ${result.projects_synced} projects from Jira. ` +
          "Manual records were preserved."
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to sync from Jira");
    } finally {
      setSyncing(false);
    }
  };

  const removeEmployee = async (accountId: string) => {
    const confirmed = window.confirm("Delete employee from local directory?");
    if (!confirmed) {
      return;
    }
    try {
      await deleteEmployee(accountId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete employee");
    }
  };

  const removeProject = async (projectId: string) => {
    const confirmed = window.confirm("Delete project from local directory?");
    if (!confirmed) {
      return;
    }
    try {
      await deleteJiraProject(projectId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete project");
    }
  };

  const saveEmployee = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await addEmployee({
        account_id: employeeForm.account_id.trim(),
        display_name: employeeForm.display_name.trim(),
        email: employeeForm.email.trim().length > 0 ? employeeForm.email.trim() : null,
        active: true,
      });
      setEmployeeForm({ account_id: "", display_name: "", email: "" });
      setMessage("Employee saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save employee");
    }
  };

  const saveProject = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await addJiraProject({
        project_id: projectForm.project_id.trim(),
        project_key: projectForm.project_key.trim(),
        name: projectForm.name.trim(),
        description: projectForm.description.trim(),
      });
      setProjectForm({ project_id: "", project_key: "", name: "", description: "" });
      setMessage("Project saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save project");
    }
  };

  return (
    <main className="layout stack">
      <header className="page-header">
        <h1>Settings</h1>
        <div className="row-between">
          <Link to="/sessions/new" className="secondary-link">
            New Session
          </Link>
          <Link to="/" className="secondary-link">
            Dashboard
          </Link>
        </div>
      </header>

      {loading ? <p className="muted">Loading settings...</p> : null}
      {error ? <p className="error-banner">{error}</p> : null}
      {message ? <p className="success-banner">{message}</p> : null}

      <section className="panel stack compact">
        <h3>Integration Tokens</h3>
        <form className="stack compact" onSubmit={saveTokens}>
          <label className="field-block">
            <span>Jira base URL</span>
            <input
              placeholder="https://your-domain.atlassian.net"
              value={jiraBaseUrl}
              onChange={(event) => setJiraBaseUrl(event.target.value)}
            />
          </label>
          <label className="field-block">
            <span>Jira token</span>
            <input
              type="password"
              placeholder="Jira API token"
              value={jiraToken}
              onChange={(event) => setJiraToken(event.target.value)}
            />
          </label>
          <label className="field-block">
            <span>Google Calendar token</span>
            <input
              type="password"
              placeholder="Google Calendar OAuth token"
              value={googleToken}
              onChange={(event) => setGoogleToken(event.target.value)}
            />
          </label>
          <button className="primary-button" type="submit">
            Save tokens
          </button>
        </form>
        {settings ? (
          <p className="muted">
            Jira token: {settings.jira_token_configured ? "configured" : "not configured"}, Calendar token:{" "}
            {settings.google_calendar_token_configured ? "configured" : "not configured"}
          </p>
        ) : null}
      </section>

      <section className="panel stack compact">
        <div className="row-between">
          <h3>Jira Directory Sync</h3>
          <button className="ghost-button" type="button" onClick={sync} disabled={syncing}>
            {syncing ? "Syncing..." : "Sync from Jira"}
          </button>
        </div>
      </section>

      <section className="panel stack compact">
        <h3>Employees</h3>
        <form className="stack compact" onSubmit={saveEmployee}>
          <div className="grid-two">
            <label className="field-block">
              <span>Account ID</span>
              <input
                value={employeeForm.account_id}
                onChange={(event) => setEmployeeForm({ ...employeeForm, account_id: event.target.value })}
                required
              />
            </label>
            <label className="field-block">
              <span>Name</span>
              <input
                value={employeeForm.display_name}
                onChange={(event) => setEmployeeForm({ ...employeeForm, display_name: event.target.value })}
                required
              />
            </label>
          </div>
          <label className="field-block">
            <span>Email (optional)</span>
            <input
              type="email"
              value={employeeForm.email}
              onChange={(event) => setEmployeeForm({ ...employeeForm, email: event.target.value })}
            />
          </label>
          <button className="ghost-button" type="submit">
            Add employee manually
          </button>
        </form>
        {employees.length === 0 ? <p className="muted">No employees yet.</p> : null}
        <ul className="list-clean">
          {employees.map((employee) => (
            <li key={employee.account_id} className="row-between">
              <span>
                {employee.display_name} {employee.email ? `(${employee.email})` : ""}
              </span>
              <button className="danger-button" type="button" onClick={() => removeEmployee(employee.account_id)}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="panel stack compact">
        <h3>Projects</h3>
        <form className="stack compact" onSubmit={saveProject}>
          <div className="grid-two">
            <label className="field-block">
              <span>Project ID</span>
              <input
                value={projectForm.project_id}
                onChange={(event) => setProjectForm({ ...projectForm, project_id: event.target.value })}
                required
              />
            </label>
            <label className="field-block">
              <span>Project key</span>
              <input
                value={projectForm.project_key}
                onChange={(event) => setProjectForm({ ...projectForm, project_key: event.target.value })}
                required
              />
            </label>
          </div>
          <label className="field-block">
            <span>Name</span>
            <input
              value={projectForm.name}
              onChange={(event) => setProjectForm({ ...projectForm, name: event.target.value })}
              required
            />
          </label>
          <label className="field-block">
            <span>Description</span>
            <input
              value={projectForm.description}
              onChange={(event) => setProjectForm({ ...projectForm, description: event.target.value })}
            />
          </label>
          <button className="ghost-button" type="submit">
            Add project manually
          </button>
        </form>
        {projects.length === 0 ? <p className="muted">No projects yet.</p> : null}
        <ul className="list-clean">
          {projects.map((project) => (
            <li key={project.project_id} className="row-between">
              <span>
                {project.project_key} - {project.name}
              </span>
              <button className="danger-button" type="button" onClick={() => removeProject(project.project_id)}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
