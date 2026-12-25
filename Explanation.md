# AI Log Analyzer: Detailed Explanation

This document explains how the project works, why it is built this way, and where it can go next. It is meant for readers who want more than the quick start.

Live deployment: `https://16.178.175.108:8501`

---

## 1. The Problem

Authentication logs are dense and repetitive. A single incident may involve hundreds of failed logins, a few successes, and several source addresses. Reading them manually is slow, and important context is easy to miss.

The project turns that raw text into a first-pass incident report. It does not replace an analyst. It reduces the time between “something looks odd” and “here is a structured hypothesis.”

---

## 2. Design Goals

| Goal | How the project meets it |
|---|---|
| Keep logs local | Ollama runs on your own machine or server |
| Avoid browser timeouts | Analysis runs as a background job |
| Stay simple to deploy | Two images and one Compose file |
| Remain readable | Streamlit UI with a plain report view |
| Be reproducible | Docker images built in CI |
| Support iteration | Separate API and UI containers |

The design favors operational simplicity over horizontal scale. That is a reasonable tradeoff for a single-team or homelab tool.

---

## 3. System Architecture

```mermaid
flowchart TB
    subgraph Client
        Browser[Analyst browser]
    end

    subgraph App
        UI[Streamlit UI]
        API[FastAPI service]
        Store[(In-memory job store)]
    end

    subgraph AI
        Ollama[Ollama runtime]
        Model[llama3.1:8b]
    end

    Browser -->|HTTP 8501| UI
    UI -->|POST /analyze| API
    UI -->|GET /jobs/id| API
    API --> Store
    API -->|Generate| Ollama
    Ollama --> Model
```

The interface below shows the analyst workflow described in this section.



### Why the UI does not call Ollama directly

If the browser called Ollama, the request would remain open for the full analysis. Proxies, browsers, and Streamlit itself can time out long before the model finishes. Moving the work behind a job endpoint makes the wait explicit and recoverable.

### Why the job store is in memory

It is the smallest possible implementation. A Python dictionary keyed by job ID is enough to prove the flow. The cost is that jobs disappear on restart, which is documented as a known limitation and the first roadmap item.

***

## 4. Request Flow in Detail

```mermaid
sequenceDiagram
    autonumber
    participant U as Analyst
    participant UI as Streamlit
    participant API as FastAPI
    participant W as Worker thread
    participant O as Ollama

    U->>UI: Submit log text
    UI->>API: POST /analyze
    API->>API: Generate job_id
    API->>API: Store status = queued
    API-->>UI: 202 Accepted
    API->>W: Start analysis in background
    UI->>API: Poll GET /jobs/{id}
    API-->>UI: status = running
    W->>O: Send prompt and logs
    O-->>W: Generated report
    W->>API: Store status = completed and result
    UI->>API: Poll GET /jobs/{id}
    API-->>UI: status = completed and report
    UI-->>U: Display report
```

The important separation is between accepting work and doing work. The POST returns quickly. The GET reports progress. The worker performs the slow model call.

***

## 5. Component Responsibilities

### Streamlit UI

- Collects log text.
- Submits the analysis request.
- Polls the job endpoint at a fixed interval.
- Renders the report or an error message.
- Keeps the page responsive while the job runs.

### FastAPI service

- Validates incoming requests.
- Creates and tracks job IDs.
- Starts background analysis.
- Exposes job status and health endpoints.
- Calls Ollama through the CrewAI workflow.

### CrewAI layer

CrewAI organizes the analysis into roles and tasks. Instead of one unstructured prompt, the workflow can separate evidence extraction from recommendation writing. This produces more consistent sections in the report.

### Ollama and llama3.1:8b

Ollama serves the model over an HTTP API. The 8B model is a balance between quality and hardware requirements. It runs on CPU, but a GPU makes the experience far better.

***

## 6. Job State Model

```mermaid
stateDiagram-v2
    [*] --> queued: POST /analyze
    queued --> running: worker starts
    running --> completed: model returns
    running --> failed: exception or timeout
    completed --> [*]
    failed --> [*]
```

| State | Meaning | What the UI does |
|---|---|---|
| `queued` | Job accepted, not started | Shows a waiting message |
| `running` | Model call in progress | Keeps polling |
| `completed` | Report is ready | Renders the report |
| `failed` | Analysis raised an error | Shows the error and suggests a retry |

A cancelled state does not exist yet. Restarting the API is the current way to abandon a run.

***

## 7. Deployment Architecture

```mermaid
flowchart LR
    subgraph GitHub
        Repo[Repository]
        Actions[GitHub Actions]
        Registry[GHCR]
    end

    subgraph VPS[Ubuntu VPS]
        Compose[Docker Compose]
        API[api container]
        UI[ui container]
        OL[ollama container]
    end

    Repo -->|push to main| Actions
    Actions -->|build and push| Registry
    Actions -->|SSH| Compose
    Registry -->|pull| Compose
    Compose --> API
    Compose --> UI
    Compose --> OL
    UI -->|http://api:8000| API
    API -->|http://ollama:11434| OL
```

The deployment below completed successfully through the GitHub Actions pipeline.





These images are from an actual deployment, not a mockup. Hostnames and addresses are redacted where needed.

### Why build in CI

Building on GitHub keeps the server small and avoids compiling dependencies on a production machine. The server only pulls a finished image and restarts containers.

### Why tag by commit SHA

Each deploy is traceable to an exact commit. Rolling back means setting `IMAGE_TAG` to a previous SHA and recreating the containers.

### Why Ollama is a Compose service in production

Locally, Ollama runs on the host for convenience. In production, running it as a service gives it a stable name, a persistent volume, and a restart policy.

***

## 8. Data Flow and Trust Boundaries

```mermaid
flowchart LR
    A[Raw logs] -->|Browser| B[UI container]
    B -->|Internal network| C[API container]
    C -->|Prompt| D[Ollama container]
    D -->|Report| C
    C -->|Job result| B
    B -->|Rendered report| E[Analyst]
```

Trust boundaries:

- The browser is untrusted input.
- The internal Docker network is trusted but not encrypted.
- The model output is untrusted text and should not be executed.
- The host and Docker socket are highly privileged.

If the app is exposed publicly, put a reverse proxy with TLS in front of the UI. Do not expose the API or Ollama ports directly.

***

## 9. API Contract

### Create a job

```http
POST /analyze
Content-Type: application/json
```

The request body carries the log text. The response is `202 Accepted` with a job ID.

### Read a job

```http
GET /jobs/{job_id}
```

Response fields:

| Field | Type | Meaning |
|---|---|---|
| `status` | string | `queued`, `running`, `completed`, or `failed` |
| `result` | string | Report text, present when completed |
| `error` | string | Failure reason, present when failed |

### Health

```http
GET /health
```

Used by container health checks and uptime monitoring.

***

## 10. Failure Modes

```mermaid
flowchart TD
    A[Job appears stuck] --> B{API reachable?}
    B -- No --> C[Check container status and API_URL]
    B -- Yes --> D{Ollama reachable?}
    D -- No --> E[Check ollama container and model pull]
    D -- Yes --> F{Model loaded?}
    F -- No --> G[Run ollama pull llama3.1:8b]
    F -- Yes --> H[Check API logs for exceptions]
    H --> I[Restart API and retry]
```

| Failure | Effect | Recovery |
|---|---|---|
| API restart | In-memory jobs lost | Resubmit |
| Ollama down | Jobs stay running or fail | Restart Ollama, retry |
| Model not pulled | First request fails | Pull the model |
| SSH key invalid | Deploy job fails | Fix `SSH_PRIVATE_KEY` |
| Wrong API URL | UI cannot submit | Set `API_URL=http://api:8000` |
| Out of memory | Container killed | Add RAM or use a smaller model |

***

## 11. Performance Characteristics

Analysis time is dominated by model inference. The rest of the stack is lightweight.

| Factor | Impact |
|---|---|
| Model size | Larger models are slower and need more RAM |
| CPU vs GPU | GPU can reduce minutes to seconds |
| Log length | Longer input means more tokens and slower generation |
| Concurrent jobs | CPU inference serializes badly under load |
| Polling interval | Shorter polling feels faster but adds requests |

For a responsive demo, keep input under a few hundred lines. For production use, add a queue and a worker pool rather than starting unbounded threads.

***

## 12. Security and Privacy

The main privacy advantage is that logs stay on infrastructure you control. That advantage disappears if you later switch to a hosted model without telling users.

Recommendations:

- Terminate TLS at a reverse proxy such as Caddy or Nginx.
- Add authentication before exposing the UI.
- Restrict egress from the API container if it does not need internet access.
- Avoid logging full request bodies in production.
- Redact credentials and tokens before analysis.
- Keep the model and base images patched.

***

## 13. Design Decisions and Tradeoffs

| Decision | Benefit | Cost |
|---|---|---|
| Background jobs | No browser timeout | More moving parts |
| In-memory store | Very simple | Jobs lost on restart |
| Local model | Privacy and no API bill | Slower without a GPU |
| Separate UI and API | Clear boundaries | Two images to build |
| Compose deployment | Easy to reason about | Not highly available |
| Commit SHA tags | Precise rollback | More image tags to store |

These are deliberate choices for a single-server deployment. A multi-tenant product would need a database, a real queue, authentication, and per-user isolation.

***

## 14. Recommended Next Steps

```mermaid
flowchart LR
    A[Working MVP] --> B[SQLite job store]
    B --> C[File upload]
    C --> D[Auth and TLS]
    D --> E[Progress stages]
    E --> F[Export and integrations]
```

1. Persist jobs in SQLite with a `jobs` table and timestamps.
2. Add cancellation so long runs can stop without an API restart.
3. Accept `.log` and `.txt` uploads instead of pasted text only.
4. Add a login gate and HTTPS before public exposure.
5. Show named stages such as “parsing,” “analyzing,” and “writing report.”
6. Add JSON export for ticketing and SIEM tools.
7. Build a small evaluation set to compare model versions objectively.

***

## 15. What “Good” Looks Like

A useful report should be specific and cautious.

Good:

- Names the source address and the time window.
- Separates observed facts from hypotheses.
- Explains why the severity is high or low.
- Gives actions that can be verified.
- Says “possible” when evidence is weak.

Weak:

- Claims an attack definitely happened from three failed logins.
- Repeats the log lines without interpretation.
- Gives generic advice such as “monitor the situation.”
- Omits the successful login that changes the severity.

Use this rubric when evaluating prompt or model changes. The report screenshot in the README is the reference example for this rubric.

***

## 16. Glossary

| Term | Meaning |
|---|---|
| Job | One analysis request tracked by an ID |
| Polling | Repeating a status request until the job finishes |
| Ollama | Local runtime that serves language models over HTTP |
| CrewAI | Framework for organizing multi-step agent workflows |
| GHCR | GitHub Container Registry |
| Image tag | Label that identifies a specific built image |
| Brute force | Repeated guessing of credentials |
| Credential stuffing | Trying leaked username and password pairs |

***

## 17. Summary

The project is a small, self-hosted pipeline: a Streamlit front end, a FastAPI job service, a CrewAI analysis layer, and a local Ollama model, all packaged with Docker and deployed by GitHub Actions.

Its strengths are privacy, clarity, and a short path from raw logs to a structured report. Its main weaknesses are the in-memory job store, the lack of authentication, and the speed of local inference. The roadmap addresses those in a sensible order.
