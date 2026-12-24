import logging
import os
import threading
import uuid
from pathlib import Path
from typing import Any

from crewai import LLM
from crewai.project import load_crew
from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger("uvicorn.error")

CREW_PATH = Path(__file__).with_name("crew.jsonc")
if not CREW_PATH.exists():
    CREW_PATH = Path(__file__).resolve().parents[1] / "crew.jsonc"

app = FastAPI(title="Incident Analyzer API")

jobs: dict[str, dict[str, Any]] = {}
analysis_lock = threading.Lock()


class AnalyzeRequest(BaseModel):
    log_text: str = Field(..., min_length=20, max_length=20000)


class JobCreated(BaseModel):
    job_id: str
    status: str


def run_analysis_job(job_id: str, log_text: str) -> None:
    jobs[job_id] = {"status": "running"}
    try:
        with analysis_lock:
            crew, defaults = load_crew(CREW_PATH)

            llm = LLM(
                model="ollama/llama3.1:8b",
                base_url=os.getenv(
                    "API_BASE", "http://host.docker.internal:11434"
                ),
                api_key="ollama",
            )

            for agent in crew.agents:
                agent.llm = llm

            result = crew.kickoff(
                inputs={**defaults, "log_data": log_text}
            )

        jobs[job_id] = {
            "status": "completed",
            "report": str(result),
        }
    except Exception as exc:
        logger.exception("Analysis job %s failed", job_id)
        jobs[job_id] = {
            "status": "failed",
            "error": str(exc),
        }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze", response_model=JobCreated, status_code=202)
def analyze(req: AnalyzeRequest, background_tasks: BackgroundTasks):
    job_id = uuid.uuid4().hex
    jobs[job_id] = {"status": "queued"}
    background_tasks.add_task(run_analysis_job, job_id, req.log_text)
    return {"job_id": job_id, "status": "queued"}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

