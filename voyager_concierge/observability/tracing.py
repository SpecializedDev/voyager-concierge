"""OpenTelemetry tracing. ADK emits agent and model spans; tools add their own."""

from __future__ import annotations

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import SpanProcessor, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from voyager_concierge.config.settings import VoyagerSettings


def add_span_processor(processor: SpanProcessor, service_name: str) -> None:
    """Attach a processor, reusing the tracer provider if ADK has already installed one."""
    provider = trace.get_tracer_provider()
    if not isinstance(provider, TracerProvider):
        provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
        trace.set_tracer_provider(provider)
    provider.add_span_processor(processor)


def configure_tracing(settings: VoyagerSettings) -> None:
    """Export spans to Cloud Trace when enabled."""
    if not settings.enable_cloud_trace:
        return
    # Optional dependency: installed with the ``gcp`` extra.
    from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter  # noqa: PLC0415

    exporter = CloudTraceSpanExporter(project_id=settings.gcp_project_id)
    add_span_processor(BatchSpanProcessor(exporter), settings.app_name)
