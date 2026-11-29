---
name: paved-road-engineering
description: "The paved road approach to engineering enablement — making the right path easy without removing team autonomy, designing optional-but-recommended developer platforms, and handling off-road deviations with clear expectations."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [platform-engineering, paved-road, engineering-enablement, developer-experience, internal-developer-platform, golden-path, microservices, developer-productivity]
    related_skills: [platform-engineering-principles, opentelemetry-deployment, opentelemetry-setup, k8s-workload-aware-scheduling, evolutionary-architecture]
    kb_source: "Cloud-Native/Platform-Engineering/paved-road-engineering-enablement.md"
---

# The Paved Road: Engineering Enablement for Microservice Teams

## Trigger Conditions

When to use this skill:
- Designing an internal developer platform (IDP) or paved road for autonomous teams
- Dealing with technology sprawl across multiple microservice teams
- Balancing team autonomy with organizational consistency and governance
- Deciding what tools, templates, and conventions to put on the paved road
- Handling teams that want to go "off-road" with non-standard technology choices
- Shifting from gatekeeper/centralized control to engineering enablement
- Measuring whether a paved road actually improves developer productivity
- Defining service scaffolding, CI/CD defaults, and self-service tooling
- Establishing expectations and responsibilities for off-road deviations

## The Core Problem: Local vs Global Optimization

Autonomous, cross-functional teams are the engine of microservice success — they ship fast because they don't wait for external approval. But autonomy without guidance leads to a fragmented technology landscape: every team solving the same infrastructure problems in slightly different ways, creating an unsupportable mess.

Individually, each team's technology choices make sense. Collectively, they create:

| Problem | Impact |
|---------|--------|
| Diverse CI/CD pipelines | Each maintained separately, no shared improvements |
| Inconsistent logging, monitoring, alerting | Hard to diagnose cross-service issues |
| Uncontrolled cloud spending | No visibility into cost per service |
| Security gaps from non-standard configs | Compliance and risk exposure |
| Knowledge silos | Only one team understands a particular technology |

The role of engineering enablement is to provide **global optimization** without sacrificing **local autonomy**.

## What Is a Paved Road?

A paved road is a set of tools, services, and conventions that make it easy for teams to do the right thing. It is the middle ground between full autonomy (chaos) and centralized control (bottleneck).

### Key Characteristics

- **Optional but strongly recommended** — Teams can go off-road if they have a compelling reason, but the paved road is the default path
- **Developer experience focused** — The paved road should be genuinely easier than alternatives, not just a compliance requirement
- **Multiple roads may be needed** — Different workloads (web backend, mobile, data processing, ML) may need different paved roads
- **Measured impact** — Track whether the paved road actually improves developer productivity and reduces incidents

## Step-by-Step Implementation

### Step 1: Mindset Shift — Become a Service Provider

Engineering enablement teams need to think of themselves as **service providers** whose customers are the product development teams.

**Action items:**
1. Conduct developer interviews to understand real pain points (not assumed ones)
2. Treat developer experience as a first-class concern in every platform decision
3. Measure success by the outcomes of the teams you enable, not by the features you build
4. Be willing to say "no" to platform-centric projects that don't serve developer needs

> **Note:** The terminology matters. "Platform engineering" can inadvertently encourage a focus on building the platform itself rather than enabling outcomes. "Engineering enablement" keeps the focus on what teams need to deliver value.

### Step 2: Design the Paved Road Components

A well-designed paved road includes these components:

| Component | Purpose | Example |
|-----------|---------|---------|
| **Service scaffolding** | Bootstrap new services with standard logging, monitoring, and deployment config | `platform init --template node-api` |
| **CI/CD pipelines** | Pre-configured build, test, and deployment pipelines usable out of the box | Shared pipeline templates in Git |
| **Infrastructure defaults** | Sensible defaults for resource sizing, networking, and security | Default resource quotas, network policies |
| **Self-service tooling** | Portals or CLI tools for provisioning resources without tickets | Web portal or CLI for namespace creation |
| **Documentation and guidance** | Clear docs explaining what the paved road provides and how to use it | Internal wiki, runbooks, decision guides |

**Implementation checklist:**
- [ ] Audit current service creation process across teams
- [ ] Identify the 3–5 most common service types and their requirements
- [ ] Create scaffolding templates for each common type
- [ ] Build or configure default CI/CD pipelines
- [ ] Define infrastructure defaults (resource limits, security baselines)
- [ ] Create self-service interfaces (CLI, web portal, or both)
- [ ] Write clear documentation with examples

### Step 3: Make the Paved Road Genuinely Easier

The paved road must be frictionless. If it takes more effort than going off-road, teams will avoid it.

**Principles:**
1. **Zero-configuration defaults** — New services should work with sensible defaults out of the box
2. **Fast feedback loops** — Build, test, deploy cycles should be quick and reliable
3. **Progressive disclosure** — Advanced options available but not required for common cases
4. **Continuous improvement** — Iterate based on developer feedback and usage data

**Example — Frictionless service creation flow:**
```
Developer runs: platform create-service --name payments-api --template node-express
  → Platform provisions:
    - Git repository with scaffolding
    - CI/CD pipeline (build, test, lint, security scan, deploy)
    - Kubernetes namespace with resource quotas
    - Monitoring dashboards and alerting rules
    - Structured logging configuration
    - Security baseline (network policies, RBAC, secret management)
  → Developer receives:
    - Repository URL and access credentials
    - Link to documentation and examples
    - Dashboard for their new service
  → Total time: < 10 minutes, no tickets, no manual approvals
```

### Step 4: Define Off-Road Policies

The paved road should be optional. Teams may have legitimate reasons to go off-road.

**Valid off-road reasons:**
- A new technology isn't yet supported on the paved road
- A specific workload has unique requirements the standard path can't meet
- An experiment or prototype needs a different setup

**Off-road expectations — communicate these clearly:**
- Teams are responsible for their own monitoring, logging, and security configuration
- They need to justify the deviation and document their approach
- They accept that support may be limited compared to paved-road services

**Example — Off-road request process:**
```
Team wants to use non-standard database
  → Submit off-road justification:
    - Business/technical reason for deviation
    - How they'll handle monitoring and alerting
    - Security implications and mitigations
    - Estimated timeline (temporary experiment vs. long-term)
  → Platform team reviews (not to block, but to understand)
  → Team proceeds with documented approach
  → Periodic check-in to see if paved road can now support their needs
```

### Step 5: Measure and Iterate

Track whether the paved road actually delivers value.

**Key metrics to measure:**

| Metric | What It Tells You |
|--------|-------------------|
| Paved road adoption rate | Percentage of teams using the paved road vs. going off-road |
| Time-to-first-deploy | How quickly a new service can go from idea to running |
| Incident rate | Whether paved-road services have fewer incidents |
| Developer satisfaction | Survey/NPS scores from teams using the platform |
| Support ticket volume | Reduction in infrastructure-related tickets |
| Cloud cost per service | Visibility and control over spending |

**Iteration cadence:**
1. Monthly: Review adoption metrics and developer feedback
2. Quarterly: Evaluate whether new paved roads are needed for emerging workload types
3. Bi-annually: Assess overall paved road strategy alignment with organizational goals

## Practical Examples

### Example 1: Multiple Paved Roads for Different Workloads

Different workload types need different paved roads:

```
Web Backend Paved Road:
  - Language: Node.js, Java, Go
  - Deployment: Kubernetes pods with HPA
  - Database: PostgreSQL or MySQL
  - Auth: OAuth2/OIDC
  - Monitoring: Prometheus + Grafana + OpenTelemetry

Data Processing Paved Road:
  - Framework: Apache Spark, Flink
  - Deployment: Managed data processing clusters
  - Storage: S3, Kafka
  - Monitoring: Job-level metrics, data quality checks

ML/ML Ops Paved Road:
  - Framework: PyTorch, TensorFlow, scikit-learn
  - Deployment: GPU-enabled Kubernetes nodes
  - Storage: Feature stores, model registries
  - Monitoring: Model drift detection, prediction latency
```

### Example 2: Service Scaffolding Template

```yaml
# Paved road template: standard REST API service
service_template: node-express-api
scaffolding:
  language: node
  framework: express
  testing: jest
  linting: eslint
  formatting: prettier
ci_cd:
  pipeline: github-actions
  stages:
    - lint
    - test
    - security-scan
    - build
    - deploy-staging
    - deploy-production
infrastructure:
  target: kubernetes
  resource_limits:
    cpu: "500m"
    memory: "512Mi"
  networking:
    ingress: true
    network_policy: default-deny
  security:
    secret_management: vault
    image_scanning: true
    pod_security_standards: baseline
observability:
  logging: structured-json
  metrics: prometheus
  tracing: opentelemetry
  dashboards: grafana-auto-provisioned
```

### Example 3: Engineering Enablement Team Structure

```
Engineering Enablement Team
├── Service Delivery (scaffolding, CI/CD, deployment tooling)
├── Developer Experience (portals, CLI tools, documentation)
├── Platform Reliability (observability, incident response for platform)
└── Platform Product Management (roadmap, metrics, developer feedback)

Key: Each sub-team has at least one person embedded in or regularly
rotating through a product development team to stay connected to
real developer needs.
```

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| Teams avoid the paved road | It's not actually easier than alternatives | Redesign for frictionless defaults; benchmark against off-road effort |
| Paved road becomes too restrictive | Platform team optimizing for control, not developer needs | Add customization options; revisit "optional but recommended" principle |
| Off-road deviations multiply | No clear expectations or accountability for going off-road | Define off-road policies; require justification and documentation |
| Platform team disconnected from developer needs | No feedback loop or embedded presence | Rotate team members into product teams; conduct regular developer interviews |
| Single paved road doesn't fit all workloads | One-size-fits-all approach | Design separate paved roads for different workload types |
| Leadership questions platform investment value | No measurable outcomes tracked | Establish and report concrete metrics: adoption rate, time-to-deploy, incident reduction |
| Paved road features unused | Built without developer input | Implement product mindset: user research, feedback loops, usage analytics |

### Paved Road Health Checklist

- [ ] Paved road is genuinely the easiest path for common workloads
- [ ] Multiple paved roads exist for different workload types
- [ ] Off-road policy is documented and communicated
- [ ] Developer feedback is collected regularly and acted upon
- [ ] Adoption metrics are tracked and visible
- [ ] Platform team measures success by developer outcomes, not features shipped
- [ ] Service scaffolding covers the top 3–5 common service types
- [ ] Documentation is clear, up-to-date, and includes examples

## Verification

- [ ] New services can be bootstrapped and deployed within an hour using the paved road
- [ ] Majority of teams use the paved road by default
- [ ] Off-road deviations are documented and justified
- [ ] Developer satisfaction surveys show positive trend
- [ ] Platform team can articulate concrete impact on developer productivity
- [ ] Infrastructure-related incident rate has decreased
- [ ] No team reports the paved road as a bottleneck or compliance hurdle

## Key Takeaways

- The paved road makes the right path the easy path without removing autonomy
- Engineering enablement teams are internal service providers, not gatekeepers
- Multiple paved roads may be needed for different workload types
- Going off-road should be allowed but with clear expectations and responsibilities
- Measure success by developer outcomes, not platform features
- The terminology matters: focus on "engineering enablement" to keep the emphasis on developer value

## References

- Source: "Enabling Microservice Success: Managing Technical, Organizational, and Cultural Challenges" by Sarah Wells (Chapter 7)
- Netflix's "paved road" approach — real-world example of optional-but-recommended developer platform
- Spotify's multiple internal developer platforms — example of workload-specific paved roads
- Related skill: `platform-engineering-principles` for broader platform engineering context
