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
        setError(err instanceof Error ? err.message : "Не удалось загрузить проекты и сотрудников");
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
      setError(err instanceof Error ? err.message : "Не удалось создать сессию");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="layout stack">
      <header className="page-header">
        <h1>Новая сессия</h1>
        <div className="row-between">
          <Link to="/settings" className="secondary-link">
            Настройки
          </Link>
          <Link to="/" className="secondary-link">
            Назад в дашборд
          </Link>
        </div>
      </header>

      {loadingProjects ? <p className="muted">Загрузка проектов...</p> : null}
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
        <p className="error-banner">Нет доступных проектов. Добавьте вручную в настройках или синхронизируйте с Jira.</p>
      ) : null}
      {!loadingProjects && employees.length === 0 ? (
        <p className="error-banner">Нет сотрудников. Добавьте вручную в настройках или синхронизируйте с Jira.</p>
      ) : null}
    </main>
  );
}
