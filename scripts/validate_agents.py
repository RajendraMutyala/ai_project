import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = [
    ROOT / "agents" / "junior_data_analyst.jsonc",
    ROOT / "agents" / "data_analyst.jsonc",
    ROOT / "agents" / "seniordataanalyst.jsonc",
]

def load_jsonc(path):
    text = path.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if not line.strip().startswith("//")]
    return json.loads("\n".join(lines))

errors = []

for path in AGENTS:
    if not path.exists():
        errors.append(f"Missing file: {path}")
        continue

    agent = load_jsonc(path)
    name = path.name

    for field in ["role", "goal", "backstory", "llm"]:
        if not agent.get(field):
            errors.append(f"{name}: missing {field}")

    if agent.get("llm") != "ollama/llama3.1:8b":
        errors.append(f"{name}: llm must be ollama/llama3.1:8b")

    settings = agent.get("settings", {})
    if settings.get("planning") is True:
        errors.append(f"{name}: planning must be false")
    if settings.get("allow_delegation") is True:
        errors.append(f"{name}: allow_delegation must be false")

if errors:
    print("Configuration check failed:")
    for error in errors:
        print(f"- {error}")
    raise SystemExit(1)

print("All agent configurations are valid.")
