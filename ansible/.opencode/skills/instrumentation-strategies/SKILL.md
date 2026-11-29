---
name: instrumentation-strategies
description: "Instrument applications for distributed tracing — white box vs black box approaches, service boundary tracing, business context enrichment, and avoiding over-instrumentation."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [instrumentation, distributed-tracing, opentelemetry, white-box, black-box, tracing-strategy]
    related_skills: [distributed-tracing-fundamentals, opentelemetry-setup]
---

# Instrumentation Strategies for Distributed Tracing

## Overview

Instrumenting applications for distributed tracing means adding code that generates span data at meaningful points in the execution flow. Getting your instrumentation strategy right is the difference between traces that illuminate problems and traces that drown you in noise.

**Why instrumentation strategy matters:**

- **Wrong approach, wrong visibility:** Black-boxing a service that needs deep internals analysis gives you nothing. White-boxing a legacy monolith you can't touch wastes effort.
- **Over-instrumentation kills signal-to-noise:** Every extra span adds overhead, storage cost, and visual clutter. Traces become unreadable when every `if` statement gets its own span.
- **Under-instrumentation hides root causes:** Missing spans at service boundaries or around database calls leave blind spots that make debugging impossible.
- **Business context is optional but essential:** A trace that shows `POST /orders took 2.4s` is interesting. A trace that shows `POST /orders for user 42, order #9876, region EU-West took 2.4s` is actionable.

The strategy depends on three dimensions:

1. **Can you modify the code?** (white box vs. black box)
2. **What level are you instrumenting?** (application vs. system)
3. **What is the right granularity?** (enough to debug, not so much that you can't see the forest)

---

## White Box vs. Black Box Instrumentation

### White Box Instrumentation

White box means you have access to and can modify the source code. This is the preferred approach because it provides the most granular and accurate trace data.

**How it works:** You insert instrumentation calls at key points in your code — typically at service boundaries, around database calls, cache operations, and external API calls. Each instrumentation call creates a span with a name, start time, and optional attributes.

**Benefits:**
- Full visibility into internal operations (DB queries, cache hits/misses, business logic)
- Ability to add custom attributes and tags that provide business context
- Precise span boundaries that match the actual work being performed

**When to use:** For all new services and any existing service where code modification is feasible and the benefit of detailed tracing justifies the effort.

### Black Box Instrumentation

Black box means you observe the service from the outside without modifying its code. This is typically done through a sidecar proxy (like Envoy in a service mesh) or network-level tracing.

**How it works:** The proxy intercepts incoming and outgoing network traffic, creating spans based on observed request/response pairs. The span contains network-level metadata (endpoint, duration, status code) but no internal details.

**Benefits:**
- No code changes required — works with any application, including legacy systems
- Consistent instrumentation across all services regardless of language
- Can be deployed and configured independently of application releases

**When to use:** For legacy systems, third-party services you cannot modify, or as a baseline when white box instrumentation is not yet available.

### Comparison

| Aspect | White Box | Black Box |
|---|---|---|
| Code changes | Required | None |
| Granularity | Fine-grained (function-level) | Coarse-grained (request-level) |
| Business context | Full custom attributes | Limited to headers |
| Deployment | With application release | Independent of app |
| Overhead | Application-level | Network-level (proxy) |
| Best for | New services, critical paths | Legacy, third-party, baseline |

---

## Application vs. System Instrumentation

**Application instrumentation** focuses on the business logic and service-level operations. It answers questions like:
- "How long did order processing take?"
- "Which database query was slow?"
- "Did the cache hit or miss?"

**System instrumentation** focuses on infrastructure-level behavior:
- CPU usage, memory allocation, disk I/O, network throughput
- "Is the host overloaded?"
- "Are there kernel-level bottlenecks?"

For distributed tracing, **application instrumentation is typically more valuable** because it directly correlates with user experience and business outcomes. System metrics belong in a monitoring system (Prometheus, Datadog); trace spans belong in your tracing system (Jaeger, Tempo, Zipkin).

---

## Step-by-Step Instrumentation Process

Follow this sequence for systematic, effective instrumentation. Each step builds on the previous one.

### Step 1: Identify Service Boundaries

Start by tracing the entry and exit points of each service. These are typically HTTP endpoints, message queue consumers, or gRPC handlers. Each boundary gets a root span for the incoming request.

**What to look for:**
- HTTP route handlers (`@GetMapping`, `app.get()`, `func handler()`)
- gRPC method handlers
- Message queue consumers (Kafka, RabbitMQ, SQS)
- Scheduled job triggers
- CLI entry points for batch processing

**Action:** Instrument the outermost layer first. If a request enters your service and no span exists, nothing downstream will be traceable.

### Step 2: Trace Outgoing Calls

Every outgoing call (HTTP requests, database queries, message production) should create a child span. This ensures the full request path is captured, including calls to downstream dependencies.

**What to trace:**
- Outbound HTTP/gRPC calls to other services
- Database queries (SELECT, INSERT, UPDATE, DELETE)
- Cache operations (Redis GET/SET, Memcached)
- Message production (publish to Kafka, send to SQS)
- External API calls (Stripe, AWS SDK, etc.)

**Action:** Use auto-instrumentation libraries where available (OpenTelemetry auto-instrumentation for your language). Fall back to manual instrumentation for custom clients.

### Step 3: Add Business Context

Enrich spans with attributes that provide business meaning: user IDs, order numbers, request types, feature flags. This makes traces searchable and filterable by business criteria.

**What to add:**
- User identifiers (anonymized if needed for privacy)
- Business entity IDs (order number, transaction ID, tenant ID)
- Request classification (API version, feature flag state)
- Environmental context (region, availability zone, deployment variant)

**Action:** Set attributes on the span, not on individual logs. Attributes propagate to all child spans, giving every span in the trace the same business context.

**⚠️ Privacy note:** Never instrument PII (personally identifiable information) unless your compliance team has approved it. Use hashed or anonymized identifiers.

### Step 4: Handle Errors Properly

Mark spans as errored when exceptions occur. Include error details as span attributes or events. This makes error identification immediate in trace views.

**What to do:**
- Set the span status to `ERROR` on unhandled exceptions
- Record the exception type and message as span attributes
- Use span events for transient errors (retries, timeouts)
- Don't swallow exceptions without marking the span

**Action:** Wrap service-boundary handlers in try/catch blocks that set span status before re-throwing or returning an error response.

### Step 5: Avoid Over-Instrumentation

Not every function call needs a span. Focus on operations that:
- Cross process boundaries (network calls, DB queries)
- Have measurable impact on latency
- Represent meaningful business operations

Excessive instrumentation increases overhead, generates noise, and makes traces harder to read.

**Rules of thumb:**
- If an operation takes < 1ms and doesn't cross boundaries, skip the span
- If a span would have the same name and attributes as its parent, merge them
- If you're creating more than ~20 spans per request, audit whether you need that many
- Use sampling to reduce volume for high-throughput, low-risk paths

---

## Practical Code Examples

### Python (OpenTelemetry)

```python
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

tracer = trace.get_tracer("order-service")

# Step 1: Service boundary (root span)
@tracer.start_as_current_span("POST /orders")
def create_order(request, span=None):
    # Step 3: Add business context
    span.set_attribute("user.id", request.user_id)
    span.set_attribute("order.region", "eu-west")

    try:
        # Step 2: Trace outgoing DB call
        with tracer.start_as_current_span("DB: insert_order") as db_span:
            db_span.set_attribute("db.system", "postgresql")
            db_span.set_attribute("db.statement", "INSERT INTO orders ...")
            order_id = db.execute_insert(request)

        span.set_attribute("order.id", order_id)

        # Step 2: Trace outgoing HTTP call
        with tracer.start_as_current_span("HTTP: charge-payment") as pay_span:
            pay_span.set_attribute("peer.service", "payment-service")
            result = payment_client.charge(order_id, request.amount)

        return {"order_id": order_id, "status": "confirmed"}

    except Exception as e:
        # Step 4: Handle errors
        span.set_status(Status(StatusCode.ERROR, str(e)))
        span.record_exception(e)
        raise
```

### Java (Spring Boot + OpenTelemetry)

```java
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.context.Context;

@RestController
public class OrderController {

    private final Tracer tracer;
    private final OrderRepository orderRepo;
    private final PaymentClient paymentClient;

    public OrderController(Tracer tracer, ...) {
        this.tracer = tracer;
        // ...
    }

    @PostMapping("/orders")
    public ResponseEntity<?> createOrder(@RequestBody OrderRequest request) {
        // Step 1: Service boundary span
        var span = tracer.spanBuilder("POST /orders")
            .setSpanKind(SpanKind.SERVER)
            .startSpan();

        try (var scope = span.makeCurrent()) {
            // Step 3: Business context
            span.setAttribute("user.id", request.getUserId());
            span.setAttribute("order.region", "eu-west");

            // Step 2: DB call
            try (var dbSpan = tracer.spanBuilder("DB: insert_order")
                    .setSpanKind(SpanKind.CLIENT)
                    .startSpan()) {
                dbSpan.setAttribute("db.system", "postgresql");
                Long orderId = orderRepo.insert(request);
                span.setAttribute("order.id", orderId);
            }

            // Step 2: Outgoing HTTP call
            try (var paySpan = tracer.spanBuilder("HTTP: charge-payment")
                    .setSpanKind(SpanKind.CLIENT)
                    .startSpan()) {
                paySpan.setAttribute("peer.service", "payment-service");
                paymentClient.charge(orderId, request.getAmount());
            }

            return ResponseEntity.ok(Map.of("order_id", orderId));

        } catch (Exception e) {
            // Step 4: Error handling
            span.recordException(e);
            span.setStatus(StatusCode.ERROR, e.getMessage());
            throw e;
        }
    }
}
```

### Node.js (Express + OpenTelemetry)

```javascript
const { trace } = require('@opentelemetry/api');

const tracer = trace.getTracer('order-service');

// Step 1: Service boundary (middleware creates root span)
app.post('/orders', async (req, res) => {
  const span = tracer.startSpan('POST /orders');
  span.setAttribute('http.method', 'POST');
  span.setAttribute('http.route', '/orders');

  try {
    // Step 3: Business context
    span.setAttribute('user.id', req.user.id);
    span.setAttribute('order.region', req.headers['x-region'] || 'us-east');

    // Step 2: DB call
    const orderId = await tracer.startActiveSpan('DB: insert_order', async (dbSpan) => {
      dbSpan.setAttribute('db.system', 'postgresql');
      return db.query('INSERT INTO orders ...', req.body);
    });

    span.setAttribute('order.id', orderId);

    // Step 2: Outgoing call
    await tracer.startActiveSpan('HTTP: charge-payment', async (paySpan) => {
      paySpan.setAttribute('peer.service', 'payment-service');
      return paymentClient.charge(orderId, req.body.amount);
    });

    span.setStatus({ code: trace.SpanStatusCode.OK });
    res.json({ order_id: orderId, status: 'confirmed' });

  } catch (error) {
    // Step 4: Error handling
    span.setStatus({ code: trace.SpanStatusCode.ERROR, message: error.message });
    span.recordException(error);
    throw error;
  } finally {
    span.end();
  }
});
```

### Black Box: Envoy Sidecar Configuration

```yaml
# envoy.yaml — automatic tracing for any service, no code changes
static_resources:
  listeners:
    - name: listener_0
      filter_chains:
        - filters:
            - name: envoy.filters.network.http_connection_manager
              typed_config:
                tracing:
                  provider:
                    name: envoy.tracers.zipkin
                    typed_config:
                      collector_cluster: zipkin-collector
                      collector_endpoint: "/api/v2/spans"
                      collector_endpoint_version: HTTP_JSON
                      shared_span_context: false
```

---

## Instrumentation Checklist

Use this checklist when instrumenting a new service or auditing an existing one.

### Foundation
- [ ] Root span created at every service entry point (HTTP, gRPC, MQ consumer)
- [ ] Context propagation headers forwarded on all outgoing calls
- [ ] Span names follow a consistent convention (e.g., `HTTP GET /orders`, `DB: query`)
- [ ] Span kinds are set correctly (`SERVER`, `CLIENT`, `PRODUCER`, `CONSUMER`)

### Visibility
- [ ] All outgoing HTTP/gRPC calls have child spans
- [ ] All database queries have child spans with `db.system` attribute
- [ ] Cache operations (GET/SET) are instrumented
- [ ] Message production and consumption are instrumented
- [ ] External API calls include `peer.service` attribute

### Business Context
- [ ] User/session identifiers added to root span
- [ ] Business entity IDs (order, transaction, tenant) set as attributes
- [ ] Feature flags or A/B test variants recorded
- [ ] PII is excluded or anonymized

### Error Handling
- [ ] Span status set to `ERROR` on exceptions
- [ ] Exception type and message recorded as attributes or events
- [ ] Retries and timeouts recorded as span events
- [ ] Error spans are not silently swallowed

### Quality
- [ ] Span count per request is reasonable (< 20 unless justified)
- [ ] No duplicate spans for the same operation
- [ ] Span durations accurately reflect actual work
- [ ] High-throughput paths use sampling to control volume
- [ ] Trace data is verified in the backend (Jaeger/Tempo) before deployment

---

## Troubleshooting

### Symptoms and Fixes

| Symptom | Likely Cause | Fix |
|---|---|---|
| Traces appear as single spans with no children | Context propagation not working | Verify headers (`traceparent`, `X-B3-*`) are forwarded on outgoing calls |
| Spans from different services don't correlate | Different trace IDs across boundaries | Ensure context is extracted from incoming headers and injected into outgoing headers |
| Traces are missing entirely | Auto-instrumentation not loaded or misconfigured | Check that the OpenTelemetry agent/library is loaded before the application starts |
| Traces show but have no business context | Attributes not set on spans | Add `span.setAttribute()` calls for user IDs, order IDs, etc. |
| High CPU/memory overhead from tracing | Over-instrumentation or no sampling | Reduce span count, enable head-based or tail-based sampling |
| Spans appear in wrong order | Clock skew between services | Ensure NTP synchronization; use wall-clock-aware backends |
| Black box spans missing in service mesh | Sidecar not injected or misconfigured | Verify Envoy sidecar is running and tracing config points to correct collector |
| Trace volume too high | No sampling configured | Configure sampling rate (e.g., 10% for dev, 1% for prod high-throughput) |

### Debugging Context Propagation

When spans don't link across services, trace the header flow:

```
Service A (sender)
  └─ Creates span with trace_id=T1, span_id=S1
  └─ Must inject into outgoing HTTP headers:
       └─ traceparent: 00-T1-S1-01   (W3C standard)
       └─ OR: X-B3-TraceId: T1, X-B3-SpanId: S1  (B3 format)

Service B (receiver)
  └─ Must extract from incoming HTTP headers
  └─ Creates child span: trace_id=T1, span_id=S2, parent=S1
```

If Service B is not creating a child span, check:
1. Does the HTTP client library support OpenTelemetry auto-instrumentation?
2. Is the tracer instance the same across modules?
3. Are you manually creating spans without inheriting the parent context?

---

## References

- **Primary source:** "Distributed Tracing in Practice" by Austin Parker, Daniel Spoonhower, Jon-Adrian Schulze, Rebecca Isaacs
- OpenTelemetry Specification: https://opentelemetry.io/docs/specs/otel/trace/
- OpenTelemetry Instrumentation Guides: https://opentelemetry.io/docs/instrumentation/
- W3C Trace Context Specification: https://www.w3.org/TR/trace-context/
- Envoy Tracing Configuration: https://www.envoyproxy.io/docs/envoy/latest/configuration/observability/tracing/tracing
