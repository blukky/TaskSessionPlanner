import { Link } from "react-router-dom";

export function DashboardPage() {
  return (
    <main className="layout">
      <section className="hero">
        <h1>AI MeetingOps Agent</h1>
        <p>Convert meeting transcripts into controlled Jira and calendar operations with branch trace.</p>
        <div className="row-between">
          <Link to="/sessions/new" className="primary-button anchor-button">
            New Session
          </Link>
          <Link to="/settings" className="ghost-button anchor-button">
            Settings
          </Link>
        </div>
      </section>
    </main>
  );
}
