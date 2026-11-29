---
name: opentelemetry-setup
description: "Set up OpenTelemetry observability for application telemetry — traces, metrics, logs, auto-instrumentation, collector pipelines, and GenAI semantic conventions for AI agent observability."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [opentelemetry, observability, tracing, metrics, logs, auto-instrumentation, collector, genai, telemetry, cloud-native]
    related_skills: [opentelemetry-deployment, opentelemetry-genai-observability]
---

# OpenTelemetry Observability Setup

## Overview

OpenTelemetry graduated to **CNCF General Availability (GA)** on May 21, 2026, backed by 12,000+ contributors across 2,000+ companies — making it the de facto standard for cloud-native observability. This skill guides you through setting up complete observability: distributed traces, metrics, and logs from instrumented applications, through the OpenTelemetry Collector, to your backend of choice.

For AI and agent systems, the **GenAI semantic conventions** provide a standardized schema for instrumenting LLM calls, agent reasoning chains, and AI tool invocations — enabling consistent telemetry across providers and observability backends without vendor lock-in.

## Trigger Conditions

- Need to add distributed tracing, metrics, or structured logging to an application
- Setting up OpenTelemetry Collector for telemetry aggregation
- Instrumenting microservices with auto-instrumentation agents
- Migrating from proprietary observability SDKs (Datadog APM, New Relic, etc.) to OpenTelemetry
- Adding GenAI semantic conventions for AI agent and LLM call observability
- Standardizing telemetry collection across a cloud-native stack
- Need to export telemetry to backends like Jaeger, Prometheus, Grafana, Loki, or Datadog

## Steps

### Step 1: Install OpenTelemetry SDK

Install the language-specific SDK and OTLP exporter. The SDK is the foundation — it provides the `Tracer`, `Meter`, and `LoggerProvider` APIs.

**Python:**

```bash
pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp
```

**Node.js:**

```bash
npm install @opentelemetry/api @opentelemetry/sdk-node @opentelemetry/exporter-trace-otlp-grpc
```

**Java (Maven):**

```xml
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-sdk</artifactId>
  <version>1.40.0</version>
</dependency>
<dependency>
  <groupId>io.opentelemetry</groupId>
  <artifactId>opentelemetry-exporter-otlp</artifactId>
  <version>1.40.0</version>
</dependency>
```

**Minimal Python SDK configuration:**

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

provider = TracerProvider()
provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint="localhost:4317"))
)
trace.set_tracer_provider(provider)

tracer = trace.get_tracer("my-app")

with tracer.start_as_current_span("process_request"):
    # Your business logic here
    pass
```

### Step 2: Configure Auto-Instrumentation

Auto-instrumentation agents add coverage with zero code changes — ideal for onboarding existing services quickly.

**Java — drop-in Java agent:**

```bash
java -javaagent:opentelemetry-javaagent.jar \
     -Dotel.service.name=my-app \
     -Dotel.exporter.otlp.endpoint=http://localhost:4317 \
     -jar my-application.jar
```

**Python — opentelemetry-instrument CLI:**

```bash
pip install opentelemetry-instrumentation

# Auto-instrument your app — no code changes
opentelemetry-instrument python my_app.py

# Or instrument specific frameworks
pip install opentelemetry-instrumentation-fastapi
opentelemetry-instrument --traces-exporter=otlp python my_app.py
```

**Node.js — auto-instrumentation:**

```javascript
const { NodeSDK } = require("@opentelemetry/sdk-node");
const { AutoInstrumentations } = require("@opentelemetry/auto-instrumentations-node");

const sdk = new NodeSDK({
  traceExporter: new OTLPSpanExporter(),
  instrumentations: [new AutoInstrumentations({})],
});
sdk.start();
```

**Environment variables (applies to all languages):**

```bash
export OTEL_SERVICE_NAME="my-app"
export OTEL_EXPORTER_OTLP_ENDPOINT="http://localhost:4317"
export OTEL_TRACES_SAMPLER="parentbased_traceidratio"
export OTEL_TRACES_SAMPLER_ARG="0.25"
```

### Step 3: Set Up the Collector

The OpenTelemetry Collector is the central pipeline — it receives, processes, and exports telemetry data. Deploy it as a sidecar, daemonset, or standalone service.

**Collector configuration (`otel-collector-config.yaml`):**

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
  hostmetrics:
    collection_interval: 10s
    scrapers:
      - cpu
      - memory
      - disk

processors:
  batch:
    timeout: 5s
    send_batch_size: 1000
  memory_limiter:
    check_interval: 1s
    limit_mib: 512
  transform:
    trace_statements:
      - context: span
        statements:
          - set(attributes["service.version"], resource.attributes["service.version"])

exporters:
  debug:
    verbosity: detailed
  otlp/jaeger:
    endpoint: jaeger:14250
    tls:
      insecure: true
  prometheus:
    endpoint: 0.0.0.0:8889
  loki:
    endpoint: http://loki:3100/loki/api/v1/push

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp/jaeger, debug]
    metrics:
      receivers: [otlp, hostmetrics]
      processors: [batch]
      exporters: [prometheus, debug]
    logs:
      receivers: [otlp]
      processors: [batch]
      exporters: [loki, debug]
```

**Run the Collector locally:**

```bash
# Download the Collector binary
# Linux
wget https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.106.0/otelcol_0.106.0_linux_amd64.tar.gz
tar xzf otelcol_0.106.0_linux_amd64.tar.gz

# macOS
wget https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.106.0/otelcol_0.106.0_darwin_amd64.tar.gz
tar xzf otelcol_0.106.0_darwin_amd64.tar.gz

# Start it
./otelcol --config=otel-collector-config.yaml
```

**Kubernetes deployment:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: otel-collector
spec:
  replicas: 2
  template:
    spec:
      containers:
      - name: otel-collector
        image: otel/opentelemetry-collector:0.106.0
        args: ["--config=/etc/otel-collector-config.yaml"]
        ports:
        - containerPort: 4317  # OTLP gRPC
        - containerPort: 4318  # OTLP HTTP
        - containerPort: 8889  # Prometheus metrics
        resources:
          limits:
            memory: "512Mi"
            cpu: "500m"
        volumeMounts:
        - name: config
          mountPath: /etc/otel-collector-config.yaml
          subPath: config.yaml
      volumes:
      - name: config
        configMap:
          name: otel-collector-config
```

### Step 4: Export to Backend

Connect the Collector exporters to your observability backends. The OTLP protocol is the universal format — every major backend supports it.

**Supported backends and exporter configurations:**

| Backend | Exporter Type | Protocol |
|---------|--------------|----------|
| Jaeger | `otlp/jaeger` | gRPC on port 14250 |
| Prometheus | `prometheus` | HTTP scrape on port 8889 |
| Grafana Loki | `loki` | HTTP push |
| Datadog | `datadog` | API key auth |
| Zipkin | `zipkin` | HTTP on port 9411 |
| Tempo | `otlp/tempo` | gRPC |
| Elasticsearch | `elasticsearch` | HTTP |

**Datadog exporter example:**

```yaml
exporters:
  datadog:
    api:
      key: "${DD_API_KEY}"
    traces:
      enabled: true
    metrics:
      enabled: true
```

**Multi-backend fan-out:**

```yaml
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp/jaeger, datadog, debug]
```

**Trace context propagation across services:**

Ensure W3C trace context headers propagate between microservices. The auto-instrumentation agents handle this automatically for supported frameworks (FastAPI, Express, Spring Boot, etc.). For custom HTTP clients, inject the context manually:

```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)
carrier = {}

# Inject trace context into outbound request headers
trace.get_current_span().get_tracer_provider()
ctx = trace.set_span_in_context(trace.get_current_span())
injector = trace.get_tracer_provider().get_tracer("injector")
# Framework-specific propagation — auto-instrumentation handles this
```

### Step 5: GenAI Semantic Conventions (for AI agents)

The GenAI semantic conventions standardize telemetry for LLM calls, agent reasoning chains, and AI tool invocations. This eliminates the incompatible schemas previously used by Langfuse, LangSmith, Arize Phoenix, and other tools.

**Four span categories:**

| Category | Purpose | Example |
|----------|---------|---------|
| **Model spans** | Individual LLM API calls | Token usage, model names, finish reasons |
| **Agent spans** | Multi-step reasoning chains | Tool calls, retrievals, sub-agent delegation |
| **Token spans** | Token-level granularity | Cost tracking, prompt analysis |
| **Content events** | Privacy-safe prompt/completion | Via span events (not attributes) |

**Enable GenAI conventions (OTel v1.36 and earlier):**

```bash
export OTEL_SEMCONV_STABILITY_OPT_IN="db,http"
```

**Instrument LLM calls with GenAI attributes:**

```python
with tracer.start_as_current_span("gen_ai.chat") as span:
    span.set_attribute("gen_ai.system", "openai")
    span.set_attribute("gen_ai.operation.name", "chat")
    span.set_attribute("gen_ai.request.model", "gpt-4o")
    span.set_attribute("gen_ai.request.temperature", 0.7)

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )

    span.set_attribute("gen_ai.response.model", response.model)
    span.set_attribute("gen_ai.usage.input_tokens", response.usage.prompt_tokens)
    span.set_attribute("gen_ai.usage.output_tokens", response.usage.completion_tokens)
    span.set_attribute("gen_ai.response.finish_reasons",
                       [response.choices[0].finish_reason])

    # Content in span events (privacy-safe — NOT attributes)
    span.add_event("gen_ai.content.prompt", {"content": prompt})
    span.add_event("gen_ai.content.completion",
                   {"content": response.choices[0].message.content})
```

**Trace agent reasoning chains:**

```python
def agent_workflow(user_query):
    with tracer.start_as_current_span("agent.workflow") as span:
        # Retrieval step
        with tracer.start_as_current_span("agent.retrieval") as ret_span:
            context = retrieve_from_vector_db(user_query)
            ret_span.set_attribute("gen_ai.usage.retrieval_count", len(context))

        # LLM reasoning step
        with tracer.start_as_current_span("gen_ai.reasoning") as reason_span:
            plan = call_llm(f"Plan: {user_query}\nContext: {context}")
            reason_span.set_attribute("gen_ai.operation.name", "plan")

        # Tool execution step
        with tracer.start_as_current_span("agent.tool_call") as tool_span:
            result = execute_tool(plan)
            tool_span.set_attribute("gen_ai.tool.name", plan.tool_name)

        # Final response
        with tracer.start_as_current_span("gen_ai.response") as resp_span:
            answer = call_llm(f"Answer: {user_query}\nResult: {result}")

        return answer
```

**Privacy-safe content handling:**

Never store prompt/completion text as span attributes — they become PII risks in production. The spec requires content in **span events** only, and the Collector can strip these events before export:

```yaml
# Collector processor to redact GenAI content
processors:
  transform:
    log_statements:
      - context: span
        statements:
          - delete_key(attributes, "gen_ai.content.*")
```

**Quick-start with OpenLLMetry (auto-instrumentation for AI frameworks):**

```bash
pip install openllmetry
```

```python
from openllmetry import instrument_all
instrument_all()
# All LLM calls now automatically traced with GenAI conventions
```

## Common Pitfalls

1. **Multiple SDK initializations** — Calling `set_tracer_provider()` or `buildAndRegisterGlobal()` more than once causes duplicate spans. Initialize once at application startup.
2. **Spans lost without a Collector** — If the OTLP exporter has no Collector to send to, telemetry is silently dropped. Verify the Collector is running and the endpoint is reachable.
3. **Content in span attributes (PII risk)** — Prompt and completion text must go in span events, never as span attributes. Attributes are permanent in telemetry stores.
4. **Missing trace context propagation** — If W3C trace context headers are not forwarded between services, distributed traces break into disconnected islands. Auto-instrumentation handles this for supported frameworks.
5. **Collector memory exhaustion** — Without a `memory_limiter` processor, the Collector can OOM under high throughput. Always configure `memory_limiter` with appropriate limits.
6. **GenAI conventions not emitted on older OTel** — On OTel v1.36 or earlier, GenAI attributes may not emit without `OTEL_SEMCONV_STABILITY_OPT_IN`. Upgrade to v1.37+ for native support.
7. **Batch processor misconfigured** — A `send_batch_size` that is too small creates excessive network overhead; too large increases latency. Tune based on your throughput.
8. **Over-instrumentation** — Not every internal function needs a span. Focus on LLM calls, tool invocations, retrievals, and service boundaries.

## Verification Checklist

- [ ] OpenTelemetry SDK installed and configured in each service
- [ ] Service name set via `OTEL_SERVICE_NAME` (or equivalent config)
- [ ] OTLP exporter endpoint points to a running Collector
- [ ] Collector receives OTLP data on ports 4317 (gRPC) / 4318 (HTTP)
- [ ] Collector `debug` exporter shows spans, metrics, and logs
- [ ] Traces visible in tracing backend (Jaeger, Tempo, etc.)
- [ ] Metrics visible in metrics backend (Prometheus, etc.)
- [ ] Trace context propagates across service boundaries
- [ ] Resource attributes (`service.name`, `service.version`) correctly set
- [ ] `memory_limiter` processor configured on the Collector
- [ ] GenAI semantic conventions enabled (`OTEL_SEMCONV_STABILITY_OPT_IN` if on v1.36 or earlier)
- [ ] LLM calls instrumented with `gen_ai.system`, `gen_ai.operation.name`, and token usage attributes
- [ ] Agent reasoning chains traced with child spans (retrieval → reasoning → tool call → response)
- [ ] Content stored in span events, not span attributes
- [ ] No span loss under expected load (verify with synthetic traces)

## References

- [OpenTelemetry Official Site](https://opentelemetry.io/)
- [OpenTelemetry Collector Configuration Reference](https://opentelemetry.io/docs/collector/configuration/)
- [OpenTelemetry GenAI Semantic Conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
- [OpenTelemetry Java Auto-Instrumentation](https://opentelemetry.io/docs/languages/java/automatic/)
- [OpenTelemetry Python SDK](https://opentelemetry.io/docs/languages/python/)
- [CNCF Project Graduation Criteria](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)
- [OpenTelemetry GA Announcement (CNCF, May 2026)](https://www.cncf.io/announcements/2026/05/21/cloud-native-computing-foundation-announces-opentelemetrys-graduation/)
- [OpenTelemetry Hits General Availability (TheNewStack)](https://thenewstack.io/opentelemetry-hits-general-availability/)
- [OpenLLMetry SDK](https://github.com/traceloop/openllmetry)
