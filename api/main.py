import os
from crewai import LLM
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from crewai.project import load_crew

CREW_PATH = Path(__file__).resolve().parents[1] / "crew.jsonc"

app = FastAPI(title="Incident Analyzer API")

class AnalyzeRequest(BaseModel):
    log_text: str = Field(..., min_length=20, max_length=20000)

class AnalyzeResponse(BaseModel):
    report: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    try:
        crew, defaults = load_crew(CREW_PATH)
        llm = LLM(
            model="ollama/llama3.1:8b",
            base_url=os.getenv("API_BASE", "http://host.docker.internal:11434"),
            api_key="ollama",
        )

        for agent in crew.agents:
            agent.llm = llm 
        result = crew.kickoff(
            inputs={**defaults, "log_data": req.log_text}
        )
        return {"report": str(result)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Analysis failed") from exc
