from __future__ import annotations

from contextlib import contextmanager

from opentelemetry import trace

tracer = trace.get_tracer("meetingops")


@contextmanager
def start_span(name: str):
    with tracer.start_as_current_span(name) as span:
        yield span
