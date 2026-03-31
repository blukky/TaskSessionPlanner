import { useEffect, useMemo, useState } from "react";
import { getSession } from "api/client";
import { SessionState } from "types/session";

const ACTIVE_STATUSES = new Set([
  "created",
  "validating",
  "retrieving_context",
  "analyzing",
  "awaiting_confirmation",
  "awaiting_review",
  "executing_tools",
]);

export function usePollingSession(sessionId: string | undefined, intervalMs: number = 2500) {
  const [session, setSession] = useState<SessionState | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const shouldPoll = useMemo(() => {
    if (!sessionId) {
      return false;
    }
    if (!session) {
      return true;
    }
    return ACTIVE_STATUSES.has(session.status);
  }, [sessionId, session]);

  useEffect(() => {
    if (!sessionId) {
      return;
    }

    let active = true;
    let timer: number | null = null;

    const load = async () => {
      setLoading(true);
      try {
        const state = await getSession(sessionId);
        if (active) {
          setSession(state);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load session");
        }
      } finally {
        if (active) {
          setLoading(false);
          if (shouldPoll) {
            timer = window.setTimeout(load, intervalMs);
          }
        }
      }
    };

    load();

    return () => {
      active = false;
      if (timer) {
        window.clearTimeout(timer);
      }
    };
  }, [sessionId, intervalMs, shouldPoll]);

  return { session, setSession, loading, error };
}
