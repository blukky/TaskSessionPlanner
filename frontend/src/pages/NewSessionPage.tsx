import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { analyzeSession, createSession, getEmployees, getProjects } from "api/client";
import { SessionForm } from "components/SessionForm";
import { JiraEmployee, Project, SessionCreateRequest } from "types/session";

export function NewSessionPage() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState<Project[]>([]);
  const [employees, setEmployees] = useState<JiraEmployee[]>([]);
  const [loadingProjects, setLoadingProjects] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const [projectData, employeeData] = await Promise.all([getProjects(), getEmployees()]);
        setProjects(projectData);
        setEmployees(employeeData);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load projects and employees");
      } finally {
        setLoadingProjects(false);
      }
    };

    load();
  }, []);

  const onSubmit = async (payload: SessionCreateRequest) => {
    setSubmitting(true);
    setError(null);
    try {
      const created = await createSession(payload);
      await analyzeSession(created.session_id);
      navigate(`/sessions/${created.session_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create session");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="layout stack">
      <header className="page-header">
        <h1>New Session</h1>
        <div className="row-between">
          <Link to="/settings" className="secondary-link">
            Settings
          </Link>
          <Link to="/" className="secondary-link">
            Back to dashboard
          </Link>
        </div>
      </header>

      {loadingProjects ? <p className="muted">Loading projects...</p> : null}
      {!loadingProjects && projects.length > 0 ? (
        <SessionForm
          projects={projects}
          employees={employees}
          submitting={submitting}
          error={error}
          onSubmit={onSubmit}
        />
      ) : null}
      {!loadingProjects && projects.length === 0 ? (
        <p className="error-banner">No projects configured. Add manually in Settings or run Jira sync.</p>
      ) : null}
      {!loadingProjects && employees.length === 0 ? (
        <p className="error-banner">No employees configured. Add manually in Settings or run Jira sync.</p>
      ) : null}
    </main>
  );
}
