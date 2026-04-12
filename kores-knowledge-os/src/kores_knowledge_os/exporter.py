from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, UTC
from pathlib import Path
import json
import re

from .config import Config


LOG_HEADING_RE = re.compile(r"^## \[(?P<date>[^\]]+)\]\s+(?P<category>[^|]+?)\s+\|\s+(?P<title>.+)$")
HEALTH_COUNT_RE = re.compile(r"^- (?P<label>[^:]+): `(?P<value>\d+)`$")
BENCHMARK_RUN_RE = re.compile(r"^- Benchmark run:\s*(?P<run_at>.+)$", re.MULTILINE)
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")
URL_RE = re.compile(r"https?://[^\s)\]>]+", re.IGNORECASE)
WINDOWS_PATH_RE = re.compile(r"[A-Za-z]:\\(?:[^\\/:*?\"<>|\r\n]+\\)*[^\\/:*?\"<>|\r\n]*")
PORTAL_ID_RE = re.compile(r"(Portal\s+)\d+", re.IGNORECASE)

DEMO_MAX_BYTES = 500 * 1024
CLIENT_NAME_REPLACEMENT = "Example Client"
SAFE_EMAIL = "hello@example.com"
SAFE_BOOKING_URL = "#"
REDACTED = "[REDACTED]"
PATH_TOKEN_MARKERS = ("licqu", "users", "desktop")
SECRET_KEY_NAMES = {
    "access_key",
    "api_key",
    "token",
    "secret",
    "secret_key",
    "webhook",
    "webhook_url",
}
PHONE_KEY_MARKERS = ("phone", "mobile", "tel")
GENERIC_LEAD_BASENAMES = {"README.md", "SKILL-REGISTRY.md"}
GENERIC_LEAD_SEGMENTS = {"research", "templates", "active", "archive"}


def export_all(config: Config) -> dict[str, int]:
    data_root = config.workspace_root / "dashboard" / "public" / "data"
    data_root.mkdir(parents=True, exist_ok=True)

    stats = load_json(config.catalog_root / "stats.json")
    files = list(load_jsonl(config.catalog_root / "files.jsonl"))
    summaries = {record["file_id"]: record for record in load_jsonl(config.catalog_root / "summaries.jsonl")}
    skills = list(load_jsonl(config.catalog_root / "skills.jsonl"))
    entities = list(load_jsonl(config.catalog_root / "entities.jsonl"))
    objects = list(load_jsonl(config.catalog_root / "objects.jsonl"))
    relationships = list(load_jsonl(config.catalog_root / "relationships.jsonl"))

    write_json(data_root / "stats.json", build_stats_export(stats))
    write_json(data_root / "health.json", build_health_export(config, stats, skills, len(summaries)))
    write_json(data_root / "canonical.json", build_canonical_export(files, summaries))
    write_json(data_root / "skills.json", build_skills_export(skills, config))
    write_json(data_root / "entities.json", build_entities_export(entities))
    write_json(data_root / "objects.json", objects)
    write_json(data_root / "relationships.json", relationships)
    write_json(data_root / "activity.json", build_activity_export(config.runtime_root.parent / "wiki" / "log.md"))
    write_json(data_root / "pending.json", build_pending_export(config.runtime_root / "pending.md"))
    write_json(data_root / "wip.json", build_wip_export(config.runtime_root / "wip.md"))

    return {
        "exports_written": 10,
        "canonical_records": min(
            200,
            sum(1 for record in files if record.get("classification") == "canonical"),
        ),
        "skills_records": len(skills),
        "entities_records": len(entities),
        "objects_records": len(objects),
        "relationships_records": len(relationships),
    }


def export_demo(config: Config) -> dict[str, dict[str, int]]:
    data_root = config.workspace_root / "dashboard" / "public" / "demo"
    data_root.mkdir(parents=True, exist_ok=True)

    stats = load_json(config.catalog_root / "stats.json")
    files = list(load_jsonl(config.catalog_root / "files.jsonl"))
    summaries = {record["file_id"]: record for record in load_jsonl(config.catalog_root / "summaries.jsonl")}
    skills = list(load_jsonl(config.catalog_root / "skills.jsonl"))
    objects = list(load_jsonl(config.catalog_root / "objects.jsonl"))
    relationships = list(load_jsonl(config.catalog_root / "relationships.jsonl"))
    health = build_health_export(config, stats, skills, len(summaries))
    activity = build_activity_export(config.runtime_root.parent / "wiki" / "log.md")

    demo_files: dict[str, dict | list[dict]] = {
        "health.json": build_demo_health_export(health, len(objects), len(relationships)),
        "skills.json": build_demo_skills_export(skills, config),
        "canonical.json": build_demo_canonical_export(files, summaries, config),
        "objects.json": build_demo_objects_export(objects, config),
        "relationships.json": build_demo_relationships_export(relationships),
        "activity.json": build_demo_activity_export(activity, config),
        "stats.json": build_demo_stats_export(stats),
        "benchmark.json": build_demo_benchmark_export(config.workspace_root / "kores-knowledge-os" / "BENCHMARK.md"),
    }

    manifest: dict[str, dict[str, int]] = {}
    for filename, payload in demo_files.items():
        path = data_root / filename
        write_json(path, payload)
        size_bytes = path.stat().st_size
        if size_bytes > DEMO_MAX_BYTES:
            raise ValueError(f"Demo export exceeded 500KB limit: {filename} ({size_bytes} bytes)")
        manifest[filename] = {
            "size_bytes": size_bytes,
            "record_count": count_records(payload),
        }

    return manifest


def build_stats_export(stats: dict) -> dict:
    root_counts = stats.get("root_counts", {})
    roots = [
        {
            "name": root["name"],
            "default_classification": root["default_classification"],
            "file_count": root_counts.get(root["name"], 0),
        }
        for root in stats.get("roots", [])
    ]
    return {
        "generated_at": stats.get("generated_at"),
        "total_files": stats.get("total_files", 0),
        "classification_counts": stats.get("classification_counts", {}),
        "root_counts": root_counts,
        "top_extensions": stats.get("top_extensions", []),
        "roots": roots,
    }


def build_demo_stats_export(stats: dict) -> dict:
    roots = []
    for root in stats.get("roots", []):
        roots.append(
            {
                "name": root.get("name", ""),
                "path": "~/workspace",
                "default_classification": root.get("default_classification", ""),
                "file_count": stats.get("root_counts", {}).get(root.get("name", ""), 0),
            }
        )
    return {
        "generated_at": stats.get("generated_at"),
        "total_files": stats.get("total_files", 0),
        "classification_counts": stats.get("classification_counts", {}),
        "top_extensions": stats.get("top_extensions", []),
        "roots": roots,
    }


def build_health_export(config: Config, stats: dict, skills: list[dict], summaries_count: int = 0) -> dict:
    health_path = config.runtime_root / "health.md"
    warnings = parse_bullet_section(health_path.read_text(encoding="utf-8"), "Warnings") if health_path.exists() else []
    counts = parse_health_counts(health_path) if health_path.exists() else {}
    lint_warning_count = counts.get("Lint warnings", 0)
    generated_at = stats.get("generated_at", datetime.now(UTC).isoformat())
    claude_context_path = config.workspace_root / "CLAUDE.md"
    agents_context_path = config.workspace_root / "AGENTS.md"
    return {
        "generated_at": generated_at,
        "total_files": stats.get("total_files", 0),
        "canonical": stats.get("classification_counts", {}).get("canonical", 0),
        "working_memory": stats.get("classification_counts", {}).get("working_memory", 0),
        "volatile_exhaust": stats.get("classification_counts", {}).get("volatile_exhaust", 0),
        "skills_count": len(skills),
        "summaries_count": summaries_count,
        "lint_warning_count": lint_warning_count,
        "claude_context_path": str(claude_context_path),
        "agents_context_path": str(agents_context_path),
        "claude_context_exists": claude_context_path.exists(),
        "agents_context_exists": agents_context_path.exists(),
        "antigravity_context_exists": (config.workspace_root / "ANTIGRAVITY.md").exists(),
        "codex_context_exists": agents_context_path.exists(),
        "cursorrules_context_exists": (config.workspace_root / ".cursorrules").exists(),
        "last_bootstrap": generated_at,
        "warnings": warnings,
    }


def build_demo_health_export(health: dict, objects_count: int, relationships_count: int) -> dict:
    payload = dict(health)
    payload["objects_count"] = objects_count
    payload["relationships_count"] = relationships_count
    payload["warnings"] = [sanitize_text(item) for item in health.get("warnings", [])]
    return payload


def build_canonical_export(files: list[dict], summaries: dict[str, dict]) -> list[dict]:
    records: list[dict] = []
    for record in files:
        if record.get("classification") != "canonical":
            continue
        summary = summaries.get(record["file_id"], {})
        records.append(
            {
                "file_id": record["file_id"],
                "relative_path": record["relative_path"].replace("\\", "/"),
                "extension": record["extension"],
                "basename": record["basename"],
                "tags": record.get("tags", []),
                "modified_at": record.get("modified_at", ""),
                "title": summary.get("title", ""),
                "description": summary.get("description", ""),
            }
        )

    records.sort(key=lambda item: item["relative_path"])
    return records[:200]


def build_demo_canonical_export(files: list[dict], summaries: dict[str, dict], config: Config) -> list[dict]:
    records: list[dict] = []
    for record in build_canonical_export(files, summaries):
        relative_path = sanitize_lead_relative_path(sanitize_relative_path(record.get("relative_path", "")))
        basename = Path(relative_path).name if relative_path else record.get("basename", "")
        item = {
            "relative_path": relative_path,
            "extension": record.get("extension", ""),
            "basename": basename,
            "tags": record.get("tags", []),
            "title": sanitize_text(record.get("title", ""), config),
            "description": sanitize_text(record.get("description", ""), config),
        }
        records.append(item)
    records.sort(key=lambda item: item["relative_path"])
    return records[:100]


def build_skills_export(skills: list[dict], config: Config) -> list[dict]:
    records: list[dict] = []
    for record in skills:
        source_path = sanitize_absolute_path(record.get("absolute_path", ""), config)
        records.append(
            {
                "skill_name": record.get("skill_name", ""),
                "title": record.get("title", ""),
                "description": record.get("description", ""),
                "tags": record.get("tags", []),
                "root_name": record.get("root_name", ""),
                "source_path": source_path,
            }
        )
    return records


def build_demo_skills_export(skills: list[dict], config: Config) -> list[dict]:
    records: list[dict] = []
    for record in skills:
        source_path = sanitize_relative_path(sanitize_absolute_path(record.get("absolute_path", ""), config))
        records.append(
            {
                "skill_name": record.get("skill_name", ""),
                "title": sanitize_text(record.get("title", ""), config),
                "description": sanitize_text(record.get("description", ""), config),
                "tags": record.get("tags", []),
                "root_name": record.get("root_name", ""),
                "source_path": source_path,
            }
        )
    records.sort(key=lambda item: (item["root_name"], item["skill_name"]))
    return records[:200]


def build_entities_export(entities: list[dict]) -> list[dict]:
    return [
        {
            "entity_name": record.get("entity_name", ""),
            "entity_type": record.get("entity_type", "unknown"),
            "source_path": Path(record.get("source_path", "")).name,
        }
        for record in entities
    ]


def build_demo_objects_export(objects: list[dict], config: Config) -> list[dict]:
    records: list[dict] = []
    for record in objects:
        source_path = record.get("metadata", {}).get("source_path", "")
        entity_name = record.get("name", "")
        if is_lead_path(source_path):
            entity_name = CLIENT_NAME_REPLACEMENT
        records.append(
            {
                "entity_name": sanitize_text(entity_name, config),
                "entity_type": record.get("entity_type", "unknown"),
                "confidence": record.get("metadata", {}).get("confidence", 0),
                "properties": sanitize_properties(record.get("properties", {}), config),
            }
        )
    return records


def build_demo_relationships_export(relationships: list[dict]) -> list[dict]:
    return relationships


def build_activity_export(log_path: Path) -> dict:
    entries: list[dict] = []
    if not log_path.exists():
        return {"entries": entries}

    current: dict | None = None
    for raw_line in log_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip()
        match = LOG_HEADING_RE.match(line)
        if match:
            if current:
                entries.append(current)
            current = {
                "date": match.group("date"),
                "category": match.group("category").strip(),
                "title": match.group("title").strip(),
                "bullets": [],
            }
            continue
        if not current:
            continue
        stripped = line.strip()
        if stripped.startswith("- "):
            current["bullets"].append(stripped[2:].strip())
        elif stripped == "---":
            entries.append(current)
            current = None
    if current:
        entries.append(current)
    return {"entries": entries}


def build_demo_activity_export(activity: dict, config: Config) -> dict:
    entries: list[dict] = []
    for entry in activity.get("entries", []):
        bullets = []
        for bullet in entry.get("bullets", []):
            sanitized = sanitize_text(bullet, config)
            if sanitized:
                bullets.append(sanitized)
        entries.append(
            {
                "date": entry.get("date", ""),
                "category": entry.get("category", ""),
                "title": sanitize_text(entry.get("title", ""), config),
                "bullets": bullets,
            }
        )
    return {"entries": entries}


def build_pending_export(pending_path: Path) -> dict:
    if not pending_path.exists():
        return {"active": [], "blocked": []}
    content = pending_path.read_text(encoding="utf-8")
    return {
        "active": parse_bullet_section(content, "Active"),
        "blocked": parse_bullet_section(content, "Blocked"),
    }


def build_wip_export(wip_path: Path) -> dict:
    if not wip_path.exists():
        return {"current_focus": "", "last_resume_point": []}
    content = wip_path.read_text(encoding="utf-8")
    current_focus_items = parse_bullet_section(content, "Current Focus")
    return {
        "current_focus": " | ".join(current_focus_items),
        "last_resume_point": parse_bullet_section(content, "Last Safe Resume Point"),
    }


def build_demo_benchmark_export(benchmark_path: Path) -> dict:
    run_at = "2026-04-11T02:13:18Z"
    if benchmark_path.exists():
        content = benchmark_path.read_text(encoding="utf-8")
        match = BENCHMARK_RUN_RE.search(content)
        if match:
            run_at = match.group("run_at").replace("+00:00", "Z")
    return {
        "run_at": run_at,
        "warm_total": 12,
        "cold_total": 2,
        "delta": 10,
        "tasks": [
            {
                "name": "Lead qualification",
                "warm": 3,
                "cold": 0,
                "query": "research qualify melbourne litigation client icp",
                "keywords_found": ["icp", "research-template", "lead"],
            },
            {
                "name": "Content creation",
                "warm": 3,
                "cold": 1,
                "query": "linkedin post kores content copywriting",
                "keywords_found": ["copywriting", "content", "brand"],
            },
            {
                "name": "GTM planning",
                "warm": 3,
                "cold": 0,
                "query": "outreach sequence gtm pipeline",
                "keywords_found": ["gtm-strategy", "pipeline-manual", "outreach", "leads"],
            },
            {
                "name": "Tech audit",
                "warm": 3,
                "cold": 1,
                "query": "brand voice schema accessibility audit",
                "keywords_found": ["seo-audit", "brand-voice", "schema-design", "accessibility"],
            },
        ],
    }


def parse_health_counts(health_path: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for line in health_path.read_text(encoding="utf-8").splitlines():
        match = HEALTH_COUNT_RE.match(line.strip())
        if not match:
            continue
        counts[match.group("label")] = int(match.group("value"))
    return counts


def parse_bullet_section(content: str, section_name: str) -> list[str]:
    lines = content.splitlines()
    items: list[str] = []
    in_section = False

    for raw_line in lines:
        stripped = raw_line.strip()
        if stripped == f"## {section_name}":
            in_section = True
            items = []
            continue
        if in_section and stripped.startswith("## "):
            break
        if not in_section or not stripped.startswith("- "):
            continue
        value = stripped[2:].strip()
        if value.lower() == "none":
            continue
        items.append(value)

    return items


def sanitize_absolute_path(path_value: str, config: Config) -> str:
    path = Path(path_value)
    for root in config.roots:
        try:
            relative = path.relative_to(root.path)
        except ValueError:
            continue
        return f"{root.name}/{relative.as_posix()}"
    return path.name


def sanitize_relative_path(path_value: str) -> str:
    normalized = path_value.replace("\\", "/")
    lowered = normalized.lower()
    if any(marker in lowered for marker in PATH_TOKEN_MARKERS):
        return Path(normalized).name
    return normalized


def sanitize_properties(value, config: Config, key_name: str = ""):
    if isinstance(value, dict):
        sanitized: dict = {}
        for key, item in value.items():
            if is_secret_key_name(key):
                sanitized[key] = REDACTED
                continue
            sanitized[key] = sanitize_properties(item, config, key)
        return sanitized
    if isinstance(value, list):
        return [sanitize_properties(item, config, key_name) for item in value]
    if isinstance(value, str):
        if any(marker in key_name.lower() for marker in PHONE_KEY_MARKERS):
            return REDACTED
        if contains_url(value):
            return SAFE_BOOKING_URL if is_booking_url(value) else REDACTED
        if EMAIL_RE.search(value):
            return EMAIL_RE.sub(SAFE_EMAIL, value)
        return sanitize_text(value, config)
    return value


def sanitize_text(value: str, config: Config | None = None) -> str:
    sanitized = EMAIL_RE.sub(SAFE_EMAIL, value)
    if config:
        for root in config.roots:
            root_str = str(root.path)
            if root_str in sanitized:
                sanitized = sanitized.replace(root_str, root.name)
    sanitized = PORTAL_ID_RE.sub(r"\1[REDACTED]", sanitized)
    sanitized = sanitized.replace("Cal.com", "Scheduling platform")
    sanitized = sanitized.replace("cal.com", "Scheduling platform")
    sanitized = URL_RE.sub(replace_url, sanitized)
    sanitized = WINDOWS_PATH_RE.sub(lambda match: sanitize_relative_path(match.group(0)), sanitized)
    if "\\leads\\" in sanitized.lower() or "/leads/" in sanitized.lower():
        sanitized = sanitized.replace("Kores", CLIENT_NAME_REPLACEMENT)
    return sanitized


def replace_url(match: re.Match) -> str:
    url = match.group(0)
    if is_booking_url(url):
        return SAFE_BOOKING_URL
    lowered = url.lower()
    if "webhook" in lowered or "hooks." in lowered or "token=" in lowered or "key=" in lowered:
        return REDACTED
    return url


def is_booking_url(value: str) -> bool:
    lowered = value.lower()
    return "cal.com" in lowered or "booking" in lowered


def contains_url(value: str) -> bool:
    return bool(URL_RE.search(value))


def is_secret_key_name(key_name: str) -> bool:
    lowered = key_name.lower()
    return lowered in SECRET_KEY_NAMES or lowered.endswith("_token") or lowered.endswith("_secret")


def is_lead_path(path_value: str) -> bool:
    lowered = path_value.lower()
    return "\\leads\\" in lowered or "/leads/" in lowered


def sanitize_lead_relative_path(path_value: str) -> str:
    normalized = path_value.replace("\\", "/")
    if not normalized.startswith("leads/"):
        return normalized
    path = Path(normalized)
    if path.name in GENERIC_LEAD_BASENAMES:
        return normalized
    parent_parts = {part.lower() for part in path.parts[:-1]}
    if parent_parts & GENERIC_LEAD_SEGMENTS:
        return normalized
    suffix = path.suffix
    replacement_name = f"{CLIENT_NAME_REPLACEMENT}{suffix}" if suffix else CLIENT_NAME_REPLACEMENT
    if path.parent.as_posix() == ".":
        return replacement_name
    return f"{path.parent.as_posix()}/{replacement_name}"


def count_records(payload: dict | list[dict]) -> int:
    if isinstance(payload, list):
        return len(payload)
    if isinstance(payload, dict):
        if "entries" in payload and isinstance(payload["entries"], list):
            return len(payload["entries"])
        if "tasks" in payload and isinstance(payload["tasks"], list):
            return len(payload["tasks"])
    return 1


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> Iterable[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if stripped:
                yield json.loads(stripped)


def write_json(path: Path, payload: dict | list[dict]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
