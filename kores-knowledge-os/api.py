from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from pathlib import Path
from typing import Any
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from kores_knowledge_os.chat import SYSTEM_PROMPT_TEMPLATE, build_context, resolve_provider
from kores_knowledge_os.config import Config, load_config
from kores_knowledge_os.retrieval import search_all


VERSION = "1.0.0"
HOSTS = {"localhost", "127.0.0.1"}
ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

CONFIG_PATH = ROOT / "configs" / "kores-local.json"
DASHBOARD_DATA_ROOT = ROOT.parent / "dashboard" / "public" / "data"
HEALTH_PATH = DASHBOARD_DATA_ROOT / "health.json"
OBJECTS_PATH = DASHBOARD_DATA_ROOT / "objects.json"
SKILLS_PATH = DASHBOARD_DATA_ROOT / "skills.json"
PENDING_PATH = DASHBOARD_DATA_ROOT / "pending.json"
WIP_PATH = DASHBOARD_DATA_ROOT / "wip.json"
BENCHMARK_PATH = ROOT.parent / "kores-wiki" / "runtime" / "benchmark.md"
LINT_PATH = ROOT.parent / "kores-wiki" / "runtime" / "lint.md"


try:
    if not CONFIG_PATH.exists():
        print(f"Config not found at {CONFIG_PATH}", file=sys.stderr)
        raise SystemExit(1)
    CONFIG = load_config(CONFIG_PATH)
except Exception as error:  # pragma: no cover - startup guard
    print(f"Failed to load config from {CONFIG_PATH}: {error}", file=sys.stderr)
    raise SystemExit(1) from error


app = FastAPI(title="Kores OS Local API", version=VERSION, docs_url=None, redoc_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    query: str
    limit: int = 5


class BootstrapRequest(BaseModel):
    confirm: bool = False


class PendingCompleteRequest(BaseModel):
    item: str


@app.middleware("http")
async def enforce_localhost_only(request: Request, call_next):
    host = request.headers.get("host", "")
    hostname = host.split(":", 1)[0].strip().lower()
    if hostname not in HOSTS:
        return JSONResponse(status_code=403, content={"detail": "Host not allowed"})
    return await call_next(request)


def ensure_config() -> Config:
    if not CONFIG_PATH.exists():
        raise HTTPException(status_code=400, detail="Config not found")
    return CONFIG


def read_json_file(path: Path) -> Any:
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"{path.name} not found")
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_file(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def normalize_string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def normalize_pending_payload(value: Any) -> dict[str, list[str]]:
    if not isinstance(value, dict):
        return {"active": [], "blocked": [], "completed_today": []}
    return {
        "active": normalize_string_list(value.get("active")),
        "blocked": normalize_string_list(value.get("blocked")),
        "completed_today": normalize_string_list(value.get("completed_today")),
    }


def validate_limit(limit: int, minimum: int, maximum: int) -> int:
    if not isinstance(limit, int) or limit < minimum or limit > maximum:
        raise HTTPException(status_code=400, detail=f"limit must be an int between {minimum} and {maximum}")
    return limit


def call_llm_with_timeout(
    base_url: str,
    model: str,
    api_key: str | None,
    system_prompt: str,
    user_query: str,
    timeout_seconds: int,
) -> str:
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_query},
        ],
        "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(endpoint, data=data, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM API error {error.code}: {error_body[:300]}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Cannot reach LLM at {endpoint}. If using Ollama, run 'ollama serve' first. Error: {error.reason}"
        ) from error

    try:
        return body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError("LLM response was missing message content") from error


def run_chat_json(config: Config, query: str, limit: int) -> dict[str, Any]:
    base_url, model, api_key = resolve_provider(config)
    results = search_all(config, query, limit)
    context = build_context(config, query, limit)
    context_items = (
        len(results.get("files", []))
        + len(results.get("skills", []))
        + len(results.get("entities", []))
        + len(results.get("objects", []))
    )
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=context)
    response = call_llm_with_timeout(base_url, model, api_key, system_prompt, query, timeout_seconds=30)
    return {
        "query": query,
        "response": response,
        "context_items": context_items,
    }


def parse_markdown_table_row(line: str) -> list[str]:
    parts = [part.strip() for part in line.strip().strip("|").split("|")]
    return parts if parts and any(parts) else []


def parse_benchmark(path: Path) -> dict[str, Any]:
    content = path.read_text(encoding="utf-8")
    lines = content.splitlines()
    tasks: list[dict[str, Any]] = []
    in_results = False

    for line in lines:
        stripped = line.strip()
        if stripped == "## Results":
            in_results = True
            continue
        if in_results and stripped.startswith("## ") and stripped != "## Results":
            break
        if not in_results or not stripped.startswith("|"):
            continue

        row = parse_markdown_table_row(stripped)
        if len(row) != 7 or row[0] == "Task" or set("".join(row)) == {"-"}:
            continue

        tasks.append(
            {
                "task": row[0],
                "query": row[1].strip("`"),
                "top_results": row[2].split("<br>"),
                "expected_keywords": [item.strip() for item in row[3].split(",") if item.strip()],
                "keywords_found": [item.strip() for item in row[4].split(",") if item.strip()],
                "warm_score": row[5],
                "cold_baseline": row[6],
            }
        )

    warm_total = parse_total(content, "Warm total")
    cold_total = parse_total(content, "Cold total")
    return {"warm_total": warm_total, "cold_total": cold_total, "tasks": tasks}


def parse_total(content: str, label: str) -> int:
    match = re.search(rf"{re.escape(label)}:\*\*\s*(\d+)", content)
    if not match:
        return 0
    return int(match.group(1))


def parse_lint(path: Path) -> dict[str, Any]:
    content = path.read_text(encoding="utf-8")
    generated_at_match = re.search(r"Generated at:\s*`([^`]+)`", content)
    total_match = re.search(r"Issue count:\s*`(\d+)`", content)
    issues = [
        line[2:].strip()
        for line in content.splitlines()
        if line.startswith("- ")
        and not line.startswith("- Generated at:")
        and not line.startswith("- Issue count:")
    ]

    categories = {
        "orphaned_objects": [],
        "broken_relations": [],
        "broken_links": [],
        "stale_files": [],
        "secrets": [],
        "other": [],
    }

    for issue in issues:
        normalized = issue.lower()
        if normalized.startswith("object has no inbound references"):
            categories["orphaned_objects"].append(issue)
        elif normalized.startswith("broken object relation"):
            categories["broken_relations"].append(issue)
        elif "broken wiki link" in normalized:
            categories["broken_links"].append(issue)
        elif "missing from index" in normalized or "zero inbound links" in normalized:
            categories["stale_files"].append(issue)
        elif "secret" in normalized or "api key" in normalized:
            categories["secrets"].append(issue)
        else:
            categories["other"].append(issue)

    return {
        "total": int(total_match.group(1)) if total_match else len(issues),
        "categories": categories,
        "generated_at": generated_at_match.group(1) if generated_at_match else "",
    }


@app.get("/health")
def get_health():
    ensure_config()
    payload = read_json_file(HEALTH_PATH)
    payload["server"] = "running"
    payload["version"] = VERSION
    return payload


@app.get("/query")
def get_query(q: str = Query(...), limit: int = Query(10)):
    config = ensure_config()
    query_value = q.strip()
    if not query_value:
        raise HTTPException(status_code=400, detail="q must be a non-empty string")
    safe_limit = validate_limit(limit, 1, 50)
    results = search_all(config, query_value, safe_limit)
    return {
        "query": query_value,
        "files": results.get("files", []),
        "skills": results.get("skills", []),
        "entities": results.get("entities", []),
        "objects": results.get("objects", []),
    }


@app.post("/chat")
def post_chat(body: ChatRequest):
    config = ensure_config()
    query_value = body.query.strip()
    if not query_value:
        raise HTTPException(status_code=400, detail="query must be a non-empty string")
    if len(query_value) >= 500:
        raise HTTPException(status_code=400, detail="query must be under 500 chars")
    safe_limit = validate_limit(body.limit, 1, 50)

    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(run_chat_json, config, query_value, safe_limit)
            return future.result(timeout=30)
    except FutureTimeoutError as error:
        raise HTTPException(status_code=503, detail="LLM request timed out after 30 seconds") from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.get("/benchmark")
def get_benchmark():
    ensure_config()
    if not BENCHMARK_PATH.exists():
        raise HTTPException(status_code=404, detail="benchmark.md not found")
    return parse_benchmark(BENCHMARK_PATH)


@app.get("/lint")
def get_lint():
    ensure_config()
    if not LINT_PATH.exists():
        raise HTTPException(status_code=404, detail="lint.md not found")
    return parse_lint(LINT_PATH)


@app.post("/bootstrap")
def post_bootstrap(body: BootstrapRequest):
    ensure_config()
    if body.confirm is not True:
        raise HTTPException(status_code=400, detail="confirm must be true")

    command = [sys.executable, "run.py", "--config", str(CONFIG_PATH), "bootstrap"]
    started_at = time.perf_counter()
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        duration = round(time.perf_counter() - started_at, 2)
        return JSONResponse(
            status_code=504,
            content={
                "success": False,
                "message": f"Bootstrap timed out after 120 seconds: {error}",
                "duration_seconds": duration,
            },
        )

    duration = round(time.perf_counter() - started_at, 2)
    message = completed.stdout.strip() or completed.stderr.strip() or "Bootstrap completed"
    if completed.returncode != 0:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": message,
                "duration_seconds": duration,
            },
        )

    health = read_json_file(HEALTH_PATH)
    return {
        "success": True,
        "message": message,
        "duration_seconds": duration,
        "health": health,
    }


@app.get("/objects")
def get_objects(type: str | None = None, limit: int = Query(20)):
    ensure_config()
    safe_limit = validate_limit(limit, 1, 100)
    objects = read_json_file(OBJECTS_PATH)
    filtered = objects
    if type:
        object_type = type.strip().lower()
        filtered = [item for item in objects if str(item.get("entity_type", "")).lower() == object_type]
    return {"total": len(filtered), "objects": filtered[:safe_limit]}


@app.get("/skills")
def get_skills(limit: int = Query(20)):
    ensure_config()
    safe_limit = validate_limit(limit, 1, 100)
    skills = read_json_file(SKILLS_PATH)
    ranked = sorted(
        skills,
        key=lambda item: (
            0 if str(item.get("skill_name", "")).startswith("kores-") else 1,
            str(item.get("skill_name", "")).lower(),
        ),
    )
    return {"total": len(ranked), "skills": ranked[:safe_limit]}


@app.get("/pending")
def get_pending():
    ensure_config()
    return read_json_file(PENDING_PATH)


@app.post("/pending/complete")
def post_pending_complete(body: PendingCompleteRequest):
    ensure_config()
    item = body.item.strip()
    if not item:
        raise HTTPException(status_code=400, detail="item must be a non-empty string")

    pending = normalize_pending_payload(read_json_file(PENDING_PATH))
    active = pending["active"]
    completed_today = pending["completed_today"]

    if item not in active:
        return {
            "success": False,
            "active": active,
            "completed_today": completed_today,
        }

    updated_active = [entry for entry in active if entry != item]
    updated_completed = [*completed_today, item] if item not in completed_today else completed_today
    updated_payload = {
        "active": updated_active,
        "blocked": pending["blocked"],
        "completed_today": updated_completed,
    }
    write_json_file(PENDING_PATH, updated_payload)
    return {
        "success": True,
        "active": updated_active,
        "completed_today": updated_completed,
    }


@app.get("/wip")
def get_wip():
    ensure_config()
    return read_json_file(WIP_PATH)


if __name__ == "__main__":
    import uvicorn

    try:
        uvicorn.run(app, host="127.0.0.1", port=7433, log_level="info")
    except KeyboardInterrupt:
        print("Server stopped.")
