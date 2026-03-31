from __future__ import annotations

from contextlib import contextmanager
from time import perf_counter

from prometheus_client import Counter, Histogram

session_counter = Counter("meetingops_sessions_total", "Total sessions created")
error_counter = Counter("meetingops_errors_total", "Total errors", ["stage"])
stage_latency = Histogram("meetingops_stage_latency_seconds", "Latency per stage", ["stage"])
tool_calls_counter = Counter("meetingops_tool_calls_total", "Total tool calls", ["tool"])
action_items_counter = Counter("meetingops_action_items_total", "Extracted action items")
follow_up_counter = Counter("meetingops_follow_up_total", "Detected follow-up meetings")
branch_counter = Counter("meetingops_branch_decisions_total", "Branch decisions", ["step", "decision"])
unsafe_counter = Counter("meetingops_unsafe_requests_total", "Requests with security warnings")


@contextmanager
def measure_stage(stage: str):
    started = perf_counter()
    try:
        yield
    finally:
        stage_latency.labels(stage=stage).observe(perf_counter() - started)
