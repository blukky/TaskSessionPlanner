import { Link } from "react-router-dom";

export function DashboardPage() {
  return (
    <main className="layout">
      <section className="hero">
        <h1>AI MeetingOps Agent</h1>
        <p>Преобразуйте транскрипты встреч в управляемые операции Jira и календаря с прозрачным trace ветвления.</p>
        <div className="row-between">
          <Link to="/sessions/new" className="primary-button anchor-button">
            Новая сессия
          </Link>
          <Link to="/settings" className="ghost-button anchor-button">
            Настройки
          </Link>
        </div>
      </section>
    </main>
  );
}
