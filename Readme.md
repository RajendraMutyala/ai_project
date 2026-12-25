# AI Log Analyzer

> Paste authentication logs, get a structured incident report from a local LLM.

AI Log Analyzer is a self-hosted security analysis tool. It accepts raw log lines from a browser, runs them through a local Ollama model with a CrewAI analysis workflow, and returns a readable incident report with severity, likely attack type, evidence, and recommended actions.

The project is designed to run entirely on infrastructure you control. No log data is sent to a third-party AI provider.

<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 30 55 PM" src="https://github.com/user-attachments/assets/accf6e18-8db4-451b-840a-7d8ffc65876a" />

## Demo

![AI Log Analyzer report](docs/images/03-report.png)

Live deployment: `https://16.178.175.108:8501)`

---

## Documentation

- [README.md](README.md): setup, usage, deployment, and troubleshooting.
- [explanation.md](explanation.md): architecture, design decisions, failure modes, and roadmap.

---

## Why This Exists

Security teams and homelab operators often have useful logs but little time to read them line by line. Cloud AI tools are convenient but require uploading sensitive logs. This project keeps the analysis local while still giving the analyst a fast first-pass report.

It is useful for:

- Reviewing SSH or application authentication failures.
- Spotting brute-force and credential-stuffing patterns.
- Turning raw log lines into a shareable incident summary.
- Learning how a multi-agent LLM workflow behaves on real security text.

---

## Architecture at a Glance

```mermaid
flowchart LR
    A[Analyst] -->|Browser :8501| UI[Streamlit UI]
    UI -->|POST /analyze| API[FastAPI]
    API -->|202 + job_id| UI
    UI -->|GET /jobs/job_id| API
    API -->|Prompt and log lines| O[Ollama llama3.1:8b]
    O -->|Analysis text| API
    API -->|Job status and report| UI
```

The UI never talks to Ollama directly. It submits a job to the API, then polls for the result. This keeps the browser responsive even when analysis takes several minutes.

---

## Request Lifecycle

```mermaid
sequenceDiagram
    participant U as Analyst
    participant UI as Streamlit UI
    participant API as FastAPI
    participant O as Ollama

    U->>UI: Paste logs and click Analyze
    UI->>API: POST /analyze
    API->>API: Create job_id, status = queued
    API-->>UI: 202 Accepted + job_id
    UI->>API: GET /jobs/{job_id}
    API-->>UI: status = running
    API->>O: Send prompt and log lines
    O-->>API: Generated report
    API->>API: status = completed, store result
    UI->>API: GET /jobs/{job_id}
    API-->>UI: status = completed + report
    UI-->>U: Render incident report
```

---

## Features

- Local LLM analysis through Ollama, so logs stay on your machine or server.
- Background jobs, so the browser does not time out during long analysis.
- Job polling through a simple status endpoint.
- Streamlit interface for pasting logs and reading reports.
- FastAPI backend with automatic OpenAPI docs at `/docs`.
- Docker Compose setup for local development and production.
- GitHub Actions pipeline that builds images, pushes to GHCR, and deploys over SSH.
- Structured incident output with severity, evidence, and recommended actions.

---

## Screenshots

<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 28 25 PM" src="https://github.com/user-attachments/assets/377fa37f-9140-4b76-80b9-532eba2a1752" />

### Log input

![Streamlit log input](docs/images/01-input.png)

<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 31 05 PM" src="https://github.com/user-attachments/assets/57a368e5-3545-4d27-8f91-622bc728dbba" />


### Analysis in progress

![Background job running](docs/images/02-running.png)

<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 31 05 PM" src="https://github.com/user-attachments/assets/dde77f83-6a56-474c-98be-5bce1cf6e45d" />

### Generated incident report

![Generated incident report](docs/images/03-report.png)

<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 28 53 PM" src="https://github.com/user-attachments/assets/bdf23b92-cb08-4e12-94f4-d81ee6f94922" />

### Deployment evidence

| GitHub Actions | Running containers |
|---|---|
| ![GitHub Actions run](docs/images/04-actions.png) | ![Docker Compose services](docs/images/05-containers.png) |

<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 29 50 PM" src="https://github.com/user-attachments/assets/7942126b-bb43-46d5-b29c-2068ac7b3ecd" />

### Live application

![Live app on Ubuntu VPS](docs/images/06-live-app.png)

---

## Technology Stack

| Layer | Technology | Role |
|---|---|---|
| UI | Streamlit | Log input and report display |
| API | FastAPI | Job creation, status, and orchestration |
| Agents | CrewAI | Structured multi-step analysis |
| Model | Ollama with `llama3.1:8b` | Local text generation |
| Packaging | Docker and Docker Compose | Reproducible runtime |
| Registry | GitHub Container Registry | Versioned API and UI images |
| CI/CD | GitHub Actions | Build, push, and deploy |
| Host | Ubuntu VPS | Production runtime |

---

## Quick Start: Local Development

### Prerequisites

- macOS, Linux, or Windows with Docker Desktop.
- Docker Compose v2.
- Ollama installed on the host.
- At least 8 GB of free RAM for the 8B model, 16 GB recommended.

### 1. Clone the repository

```bash
git clone https://github.com/RajendraMutyala/ai_project.git
cd ai_project
```

### 2. Start Ollama and pull the model

```bash
ollama serve
ollama pull llama3.1:8b
```

Run `ollama serve` in a separate terminal if it is not already running.

### 3. Start the application

```bash
docker compose up --build
```

### 4. Open the app

| Service | URL |
|---|---|
| Streamlit UI | http://16.178.175.108:8501 |
| FastAPI docs | http://16.178.175.108:8000/docs |
| API health | http://16.178.175.108:8000/health |

---

## Using the App

1. Open the Streamlit UI.
2. Paste authentication log lines into the text area.
3. Click **Analyze**.
4. The UI receives a job ID and begins polling.
5. When the job completes, the report appears in the page.
6. Read the severity, attack hypothesis, evidence, and recommended actions.

### Example input

```text
Jan 14 10:12:01 web01 sshd[2211]: Failed password for admin from 203.0.113.44 port 44122 ssh2
Jan 14 10:12:04 web01 sshd[2213]: Failed password for admin from 203.0.113.44 port 44124 ssh2
Jan 14 10:12:07 web01 sshd[2215]: Failed password for admin from 203.0.113.44 port 44126 ssh2
Jan 14 10:13:10 web01 sshd[2230]: Accepted password for admin from 203.0.113.44 port 44140 ssh2
```

### What a good report should say

The example above shows repeated failures followed by a success from the same address. A useful report should:

- Flag possible brute-force or credential-stuffing activity.
- Rate the incident as high severity because a login succeeded.
- Identify `203.0.113.44` as the source to review.
- Recommend checking what the successful session did.
- Recommend blocking or rate-limiting the source after verification.

---

## API Reference

### `POST /analyze`

Accepts log text and starts a background analysis job.

Response:

```json
{
  "job_id": "64ca7d7b02314cbf9973de02dc83a8b6",
  "status": "queued"
}
```

HTTP status: `202 Accepted`.

### `GET /jobs/{job_id}`

Returns the current state of a job.

```json
{
  "status": "running"
}
```

When finished:

```json
{
  "status": "completed",
  "result": "Incident report text..."
}
```

Possible states:

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running
    running --> completed
    running --> failed
    completed --> [*]
    failed --> [*]
```

### `GET /health`

Returns a simple health response used by Docker and monitoring.

### `GET /docs`

Interactive Swagger UI for trying the endpoints.

---

## Project Structure

```text
ai_project/
├── .github/
│   └── workflows/
│       └── deploy.yml
├── api/
│   ├── Dockerfile
│   ├── main.py
│   ├── requirements.txt
│   └── crew.jsonc
├── ui/
│   ├── Dockerfile
│   ├── app.py
│   └── requirements.txt
├── docker-compose.yml
├── docker-compose.prod.yml
└── README.md
```

| Path | Purpose |
|---|---|
| `api/main.py` | FastAPI app, job store, and analysis trigger |
| `api/crew.jsonc` | CrewAI agent and task configuration |
| `ui/app.py` | Streamlit interface and job polling |
| `docker-compose.yml` | Local development stack |
| `docker-compose.prod.yml` | Production stack with Ollama service |
| `.github/workflows/deploy.yml` | Build and deploy pipeline |

---

## Configuration

| Variable | Used By | Example | Meaning |
|---|---|---|---|
| `API_BASE` | API | `http://ollama:11434` | Ollama endpoint |
| `API_URL` | UI | `http://api:8000` | Internal API address |
| `IMAGE_TAG` | Compose | Commit SHA | Image version to deploy |

Local and production differ mainly in how the model is reached:

| Environment | Model endpoint |
|---|---|
| Local | Ollama on the host |
| Production | `http://ollama:11434` inside Docker Compose |

Never commit a real `.env` file. Keep it on the server at `/opt/ai_project/.env`.

---

## Production Deployment

```mermaid
flowchart TD
    Dev[git push to main] --> GA[GitHub Actions]
    GA --> B1[Build API image]
    GA --> B2[Build UI image]
    B1 --> GHCR[GHCR registry]
    B2 --> GHCR
    GHCR --> SSH[SSH deploy job]
    SSH --> VPS[Ubuntu VPS]
    VPS --> C1[api container]
    VPS --> C2[ui container]
    VPS --> C3[ollama container]
    C2 -->|http://api:8000| C1
    C1 -->|http://ollama:11434| C3
```

The screenshots below show a successful build and the running production stack.
<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 30 55 PM" src="https://github.com/user-attachments/assets/41df9ab8-8902-49c0-9967-2c7cfa97f461" />

![GitHub Actions deployment](docs/images/04-actions.png)
<img width="1440" height="900" alt="Screenshot 2026-12-25 at 3 33 48 PM" src="https://github.com/user-attachments/assets/745ba16c-f104-4f4a-8203-1d4aa9b60597" />

![Production containers](docs/images/05-containers.png)

### Required GitHub secrets

| Secret | Purpose |
|---|---|
| `SSH_HOST` | Server IP or hostname |
| `SSH_USER` | Deployment user, usually `deploy` |
| `SSH_PRIVATE_KEY` | Private key for the deploy user |
| `GHCR_PAT` | Token with `read:packages` |

### First production start

```bash
cd /opt/ai_project
docker compose -f docker-compose.prod.yml exec ollama ollama pull llama3.1:8b
```

Then open:

```text
https://16.178.175.108:8501)
```

---

## Operations Cheat Sheet

```bash
# Show running services
docker compose -f docker-compose.prod.yml ps

# Follow API logs
docker compose -f docker-compose.prod.yml logs -f api

# Follow UI logs
docker compose -f docker-compose.prod.yml logs -f ui

# Restart the API, clearing in-memory jobs
docker compose -f docker-compose.prod.yml restart api

# Stop everything
docker compose -f docker-compose.prod.yml stop

# Pull the latest images and recreate containers
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| UI shows a connection error | API not reachable | Check `docker compose ps` and the `API_URL` value |
| Job stays `running` forever | Model is slow or Ollama is unreachable | Check API logs and test `ollama list` |
| `404` on a job ID | API restarted and cleared memory | Resubmit the log |
| Build fails on `ui` | Missing `ui/Dockerfile` | Confirm the file exists in the repo |
| Deploy job fails at SSH | Bad key or user permissions | Test `ssh -i key deploy@host` manually |
| Containers start but UI is blank | Wrong API URL | Use `http://api:8000` inside Compose |
| Model missing | Ollama volume is new | Run `ollama pull llama3.1:8b` |

---

## Known Limitations

- Jobs are stored in memory. An API restart cancels running jobs and deletes completed ones.
- There is no authentication. Anyone who can reach port `8501` can submit logs.
- The app is tuned for a single API worker. Multiple workers would not share the in-memory job store.
- Analysis speed depends heavily on CPU or GPU available to Ollama.
- The 8B model can miss subtle patterns and may produce confident but incorrect conclusions.
- Reports are advisory. A human should validate every high-severity finding.
- The screenshots in this README were taken from a live deployment and may differ slightly from the current UI.

---

## Security Notes

- Put the UI behind HTTPS before exposing it to the internet.
- Add authentication or an allowlist if the app is not on a private network.
- Do not paste production secrets into logs.
- Treat generated reports as untrusted text when rendering them elsewhere.
- Keep the GHCR token limited to `read:packages`.
- Rotate the deploy SSH key if it is ever exposed.

---

## Input Sources and Future Feeds

| Source | Status | Notes |
|---|---|---|
| Pasted authentication logs | Supported | Primary workflow today |
| Linux `auth.log` or `secure` | Planned | File upload and tail support |
| Syslog over TCP or UDP | Planned | Streaming ingestion |
| Cloud audit logs | Planned | AWS CloudTrail, GCP audit logs, Azure sign-in logs |
| Firewall and VPN logs | Planned | Useful for source reputation context |
| WAF logs | Planned | Web attack correlation |

A future version should normalize all sources into a common schema before analysis. That makes the prompts simpler and the reports more consistent.

---

## Roadmap

```mermaid
flowchart LR
    A[Current: paste and analyze] --> B[Persistent job store]
    B --> C[File upload and log sources]
    C --> D[Authentication and HTTPS]
    D --> E[Streaming progress]
    E --> F[Report export and ticketing]
```

Near-term priorities:

1. Move jobs from memory to SQLite so restarts do not lose work.
2. Add file upload for `.log` and `.txt` files.
3. Add basic authentication before public exposure.
4. Add a progress indicator with stage names.
5. Add JSON export for SIEM or ticket ingestion.
6. Add a small evaluation set to measure report quality across model versions.

---

## Suggestions for the Next Iteration

- Add a `job_id`-based cancellation endpoint so long runs can be stopped without restarting the API.
- Store reports with timestamps so analysts can revisit past incidents.
- Add a “confidence” field to separate strong evidence from weak guesses.
- Log token counts and runtime per job to understand cost and latency.
- Run the same sample logs against two models and compare reports before choosing a production model.
- Add a small regression suite with known log patterns and expected findings.

---

## Contributing

1. Create a feature branch.
2. Make the change with a focused commit.
3. Run the local stack and test the UI flow.
4. Open a pull request describing the behavior change.

---
## Author

Rajendra Mutyala ([@RajendraMutyala](https://github.com/RajendraMutyala))

---
## License

MIT License

Copyright (c) 2026 Rajendra Mutyala
