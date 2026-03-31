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
      setError(err instanceof Error ? err.message : "Не удалось загрузить настройки");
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
      setMessage("Токены обновлены.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось обновить токены");
    }
  };

  const sync = async () => {
    setSyncing(true);
    setError(null);
    setMessage(null);
    try {
      const result = await syncJiraDirectory();
      setMessage(
        `Синхронизировано сотрудников: ${result.employees_synced}, проектов: ${result.projects_synced}. ` +
          "Ручные записи сохранены."
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось синхронизировать данные из Jira");
    } finally {
      setSyncing(false);
    }
  };

  const removeEmployee = async (accountId: string) => {
    const confirmed = window.confirm("Удалить сотрудника из локального справочника?");
    if (!confirmed) {
      return;
    }
    try {
      await deleteEmployee(accountId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось удалить сотрудника");
    }
  };

  const removeProject = async (projectId: string) => {
    const confirmed = window.confirm("Удалить проект из локального справочника?");
    if (!confirmed) {
      return;
    }
    try {
      await deleteJiraProject(projectId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось удалить проект");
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
      setMessage("Сотрудник сохранён.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось сохранить сотрудника");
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
      setMessage("Проект сохранён.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось сохранить проект");
    }
  };

  return (
    <main className="layout stack">
      <header className="page-header">
        <h1>Настройки</h1>
        <div className="row-between">
          <Link to="/sessions/new" className="secondary-link">
            Новая сессия
          </Link>
          <Link to="/" className="secondary-link">
            Дашборд
          </Link>
        </div>
      </header>

      {loading ? <p className="muted">Загрузка настроек...</p> : null}
      {error ? <p className="error-banner">{error}</p> : null}
      {message ? <p className="success-banner">{message}</p> : null}

      <section className="panel stack compact">
        <h3>Токены интеграций</h3>
        <form className="stack compact" onSubmit={saveTokens}>
          <label className="field-block">
            <span>Базовый URL Jira</span>
            <input
              placeholder="https://your-domain.atlassian.net"
              value={jiraBaseUrl}
              onChange={(event) => setJiraBaseUrl(event.target.value)}
            />
          </label>
          <label className="field-block">
            <span>Токен Jira</span>
            <input
              type="password"
              placeholder="API-токен Jira"
              value={jiraToken}
              onChange={(event) => setJiraToken(event.target.value)}
            />
          </label>
          <label className="field-block">
            <span>Токен Google Calendar</span>
            <input
              type="password"
              placeholder="OAuth-токен Google Calendar"
              value={googleToken}
              onChange={(event) => setGoogleToken(event.target.value)}
            />
          </label>
          <button className="primary-button" type="submit">
            Сохранить токены
          </button>
        </form>
        {settings ? (
          <p className="muted">
            Токен Jira: {settings.jira_token_configured ? "настроен" : "не настроен"}, токен календаря:{" "}
            {settings.google_calendar_token_configured ? "настроен" : "не настроен"}
          </p>
        ) : null}
      </section>

      {settings ? (
        <section className="panel stack compact">
          <h3>Конфигурация LLM (ENV)</h3>
          <p className="muted">
            Управляется переменными окружения backend (`LLM_*`). Обновите `.env`/docker env и перезапустите API.
          </p>
          <ul className="list-clean">
            <li className="row-between">
              <span>Включено</span>
              <strong>{settings.llm_enabled ? "да" : "нет"}</strong>
            </li>
            <li className="row-between">
              <span>Провайдер</span>
              <strong>{settings.llm_provider}</strong>
            </li>
            <li className="row-between">
              <span>Модель</span>
              <strong>{settings.llm_model}</strong>
            </li>
            <li className="row-between">
              <span>API-ключ</span>
              <strong>{settings.llm_api_key_configured ? "настроен" : "не настроен"}</strong>
            </li>
            <li className="row-between">
              <span>Базовый URL</span>
              <strong>{settings.llm_base_url ?? "URL провайдера по умолчанию"}</strong>
            </li>
            <li className="row-between">
              <span>Температура</span>
              <strong>{settings.llm_temperature}</strong>
            </li>
            <li className="row-between">
              <span>Макс. токенов</span>
              <strong>{settings.llm_max_tokens}</strong>
            </li>
            <li className="row-between">
              <span>Таймаут (с)</span>
              <strong>{settings.llm_timeout_seconds}</strong>
            </li>
            <li className="row-between">
              <span>Макс. попыток</span>
              <strong>{settings.llm_max_retries}</strong>
            </li>
            <li className="row-between">
              <span>Fallback на правила</span>
              <strong>{settings.llm_fallback_to_rule_based ? "включён" : "выключен"}</strong>
            </li>
          </ul>
        </section>
      ) : null}

      <section className="panel stack compact">
        <div className="row-between">
          <h3>Синхронизация справочника Jira</h3>
          <button className="ghost-button" type="button" onClick={sync} disabled={syncing}>
            {syncing ? "Синхронизация..." : "Синхронизировать из Jira"}
          </button>
        </div>
      </section>

      <section className="panel stack compact">
        <h3>Сотрудники</h3>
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
              <span>Имя</span>
              <input
                value={employeeForm.display_name}
                onChange={(event) => setEmployeeForm({ ...employeeForm, display_name: event.target.value })}
                required
              />
            </label>
          </div>
          <label className="field-block">
            <span>Email (необязательно)</span>
            <input
              type="email"
              value={employeeForm.email}
              onChange={(event) => setEmployeeForm({ ...employeeForm, email: event.target.value })}
            />
          </label>
          <button className="ghost-button" type="submit">
            Добавить сотрудника вручную
          </button>
        </form>
        {employees.length === 0 ? <p className="muted">Сотрудников пока нет.</p> : null}
        <ul className="list-clean">
          {employees.map((employee) => (
            <li key={employee.account_id} className="row-between">
              <span>
                {employee.display_name} {employee.email ? `(${employee.email})` : ""}
              </span>
              <button className="danger-button" type="button" onClick={() => removeEmployee(employee.account_id)}>
                Удалить
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section className="panel stack compact">
        <h3>Проекты</h3>
        <form className="stack compact" onSubmit={saveProject}>
          <div className="grid-two">
            <label className="field-block">
              <span>ID проекта</span>
              <input
                value={projectForm.project_id}
                onChange={(event) => setProjectForm({ ...projectForm, project_id: event.target.value })}
                required
              />
            </label>
            <label className="field-block">
              <span>Ключ проекта</span>
              <input
                value={projectForm.project_key}
                onChange={(event) => setProjectForm({ ...projectForm, project_key: event.target.value })}
                required
              />
            </label>
          </div>
          <label className="field-block">
            <span>Название</span>
            <input
              value={projectForm.name}
              onChange={(event) => setProjectForm({ ...projectForm, name: event.target.value })}
              required
            />
          </label>
          <label className="field-block">
            <span>Описание</span>
            <input
              value={projectForm.description}
              onChange={(event) => setProjectForm({ ...projectForm, description: event.target.value })}
            />
          </label>
          <button className="ghost-button" type="submit">
            Добавить проект вручную
          </button>
        </form>
        {projects.length === 0 ? <p className="muted">Проектов пока нет.</p> : null}
        <ul className="list-clean">
          {projects.map((project) => (
            <li key={project.project_id} className="row-between">
              <span>
                {project.project_key} - {project.name}
              </span>
              <button className="danger-button" type="button" onClick={() => removeProject(project.project_id)}>
                Удалить
              </button>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
