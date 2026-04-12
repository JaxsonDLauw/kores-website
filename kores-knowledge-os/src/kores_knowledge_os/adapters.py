from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
import json
import re
import shutil

from .config import Config
from .retrieval import search_skills


TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-\.]+")
SKILL_HINTS = {
    "ai",
    "audit",
    "automation",
    "brand",
    "content",
    "copy",
    "crm",
    "design",
    "discord",
    "hubspot",
    "lead",
    "marketing",
    "notion",
    "outreach",
    "pipeline",
    "research",
    "sales",
    "schema",
    "seo",
    "social",
    "website",
}
PATH_PENALTIES = ("\\tmp\\", "/tmp/", "\\scratch\\", "/scratch/", "\\archive\\", "/archive/")
KORES_SKILL_PATHS = ("\\kores-knowledge-os\\skills\\", "/kores-knowledge-os/skills/")
PLACEHOLDER_DESCRIPTIONS = {"", "-", ">", "\"-\"", "\" > \""}
PLACEMENT_MAP = {
    "CLAUDE.md": "CLAUDE.md",
    "AGENTS-CODEX.md": "AGENTS.md",
    ".cursorrules": ".cursorrules",
    "llms.txt": "llms.txt",
    "ANTIGRAVITY.md": "ANTIGRAVITY.md",
}


def generate_adapters(config: Config, output_dir: Path) -> dict[str, Path]:
    """
    Reads live catalog data and generates all adapter files.
    Returns dict with paths of generated files.
    """
    timestamp = datetime.now(UTC).isoformat()
    output_dir.mkdir(parents=True, exist_ok=True)

    files = read_jsonl(config.catalog_root / "files.jsonl")
    skills = read_jsonl(config.catalog_root / "skills.jsonl")
    objects = read_jsonl(config.catalog_root / "objects.jsonl")
    shared = load_shared_context(config)
    shared_skills = shared.get("skills", [])
    shared_objects = shared.get("objects", []) + shared.get("decisions", [])
    summaries = {
        item.get("file_id", ""): item
        for item in read_jsonl(config.catalog_root / "summaries.jsonl")
        if item.get("file_id")
    }

    wip_lines = read_text_lines(config.runtime_root / "wip.md", 30)
    pending_lines = read_text_lines(config.runtime_root / "pending.md", 20)
    all_skills = merge_skills(skills, shared_skills)
    all_objects = merge_objects(objects, shared_objects)
    config_object = select_config_object(all_objects) or select_config_object(objects)
    workspace_name = config.name
    identity_name = string_property(config_object, "name") or config.name
    tagline = string_property(config_object, "tagline") or "A Kores OS workspace"
    machine_context = load_machine_context()

    canonical_docs = build_canonical_documents(files, summaries)
    ranked_skills = rank_skills(config, all_skills, config_object, wip_lines, pending_lines)
    top_objects = rank_objects(all_objects, 10)
    health = {
        **load_health(config, files, skills, objects),
        "workspace_name": identity_name,
        "tagline": tagline,
        "claude_context_path": str(config.workspace_root / "CLAUDE.md"),
        "agents_context_path": str(config.workspace_root / "AGENTS.md"),
        "available_skills": ranked_skills[:10],
    }
    relationships_count = count_jsonl_records(config.catalog_root / "relationships.jsonl")

    files_by_name = {
        "CLAUDE.md": build_claude_md(
            workspace_name=workspace_name,
            tagline=tagline,
            timestamp=timestamp,
            health=health,
            top_skills=ranked_skills[:20],
            top_objects=top_objects,
            machine_context=machine_context,
            wip_lines=wip_lines,
            pending_lines=pending_lines,
        ),
        "AGENTS-CODEX.md": build_agents_codex_md(
            name=identity_name,
            tagline=tagline,
            timestamp=timestamp,
            top_skills=ranked_skills[:15],
            canonical_docs=canonical_docs,
        ),
        ".cursorrules": build_cursor_rules(
            timestamp=timestamp,
            skills=ranked_skills[:10],
        ),
        "llms.txt": build_llms_txt(
            config=config,
            name=identity_name,
            tagline=tagline,
            canonical_docs=canonical_docs,
            skills=ranked_skills[:30],
        ),
        "ANTIGRAVITY.md": build_antigravity_md(
            timestamp=timestamp,
            health=health,
            relationships_count=relationships_count,
            skill_roots=top_skill_roots(skills, 5),
            wip_lines=read_text_lines(config.runtime_root / "wip.md", 20),
            machine_context_path=str(Path.home() / ".kores" / "machine.md"),
        ),
    }

    written: dict[str, Path] = {}
    for filename, content in files_by_name.items():
        path = output_dir / filename
        path.write_text(content, encoding="utf-8")
        written[filename] = path

    return written


def place_adapters(config: Config, output_dir: Path) -> dict[str, Path]:
    """
    Copies generated adapter files to their canonical locations
    so every AI tool reads them automatically without human action.
    Never overwrites with an older file — checks timestamp first.
    Returns dict of destination paths actually written.
    """
    placed: dict[str, Path] = {}

    for source_name, destination_name in PLACEMENT_MAP.items():
        source_path = output_dir / source_name
        destination_path = config.workspace_root / destination_name

        if not source_path.exists():
            print(f"Skipped {source_name} -> {destination_path} (source missing)")
            continue

        try:
            if destination_path.exists() and destination_path.stat().st_mtime >= source_path.stat().st_mtime:
                print(f"Skipped {source_name} -> {destination_path} (destination is newer)")
                continue
            shutil.copy2(source_path, destination_path)
            print(f"Placed {source_name} -> {destination_path}")
            placed[source_name] = destination_path
        except OSError as error:
            print(f"Skipped {source_name} -> {destination_path} ({error})")

    return placed


def load_shared_context(config: Config | None = None) -> dict:
    """
    Reads ~/.kores/shared/ for cross-project knowledge.
    Returns empty dict gracefully if nothing exists yet.
    """
    shared_root = config.shared_root if config is not None else Path.home() / ".kores" / "shared"
    try:
        shared_root.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return {
        "skills": read_jsonl(shared_root / "skills.jsonl"),
        "objects": read_jsonl(shared_root / "objects.jsonl"),
        "decisions": read_jsonl(shared_root / "decisions.jsonl"),
    }


def load_machine_context() -> str:
    machine_md_path = Path.home() / ".kores" / "machine.md"
    try:
        if machine_md_path.exists():
            return machine_md_path.read_text(encoding="utf-8")[:1500].strip()
    except OSError:
        return ""
    return ""


def sync_shared(config: Config) -> dict[str, Path]:
    """
    Syncs high-confidence canonical knowledge into ~/.kores/shared/.
    Never overwrites existing records; only appends new ones.
    """
    shared_root = config.shared_root
    shared_root.mkdir(parents=True, exist_ok=True)

    files = read_jsonl(config.catalog_root / "files.jsonl")
    canonical_by_path = {
        record.get("absolute_path", "").lower()
        for record in files
        if record.get("classification") == "canonical"
    }
    skills = read_jsonl(config.catalog_root / "skills.jsonl")
    objects = read_jsonl(config.catalog_root / "objects.jsonl")

    skill_entries = [
        record
        for record in skills
        if record.get("root_name") == "antigravity_skills"
    ]
    object_entries = [
        record
        for record in objects
        if object_is_syncable(record, canonical_by_path)
    ]
    decision_entries = [
        record
        for record in object_entries
        if record.get("entity_type") == "decision"
    ]

    results = {
        "skills.jsonl": append_jsonl_unique(shared_root / "skills.jsonl", skill_entries, shared_skill_record_key),
        "objects.jsonl": append_jsonl_unique(shared_root / "objects.jsonl", object_entries, object_record_key),
        "decisions.jsonl": append_jsonl_unique(shared_root / "decisions.jsonl", decision_entries, object_record_key),
    }
    return results


def build_claude_md(
    workspace_name: str,
    tagline: str,
    timestamp: str,
    health: dict[str, int],
    top_skills: list[dict],
    top_objects: list[dict],
    machine_context: str,
    wip_lines: list[str],
    pending_lines: list[str],
) -> str:
    lines = [
        f"# {workspace_name} — Kores OS Context",
        f"Generated: {timestamp}",
        "",
        f"> {tagline}",
        "",
        "## Workspace stats",
        f"- Files indexed: {health['total_files']}",
        f"- Canonical docs: {health['canonical']}",
        f"- Skills: {health['skills_count']}",
        f"- Typed objects: {health['objects_count']}",
        "",
    ]
    if machine_context:
        lines.extend(
            [
                "## Machine context",
                machine_context,
                "",
            ]
        )
    lines.extend(
        [
            "## Startup sequence",
            "1. Read this file",
            "2. Read AGENTS.md if present",
            "3. Read kores-wiki/wiki/overview.md if present",
            "4. Read kores-wiki/runtime/pending.md",
            "",
            "## Kores OS commands",
            '- python run.py query "topic" — search catalog',
            '- python run.py chat "question" — ask with workspace context',
            "- python run.py bootstrap — refresh everything",
            "- python run.py generate-adapters — regenerate these files",
            "",
            "## Top 20 skills",
        ]
    )
    lines.extend(format_skill_lines(top_skills, 80))
    lines.extend(["", "## Top 10 objects"])
    lines.extend(format_object_lines(top_objects))
    lines.extend(["", "## Current focus"])
    lines.extend(wip_lines or ["No current focus captured."])
    lines.extend(["", "## Open items"])
    lines.extend(pending_lines or ["No open items captured."])
    return "\n".join(lines) + "\n"


def build_agents_codex_md(
    name: str,
    tagline: str,
    timestamp: str,
    top_skills: list[dict],
    canonical_docs: list[dict],
) -> str:
    def shorten_description(value: str, limit: int = 72) -> str:
        compact = " ".join(value.split())
        if len(compact) <= limit:
            return compact
        trimmed = compact[:limit].rstrip()
        if " " not in trimmed:
            return trimmed
        return trimmed.rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."

    lines = [
        f"# {name} AGENTS — Kores OS",
        timestamp,
        "",
        "## Identity",
        f"- {name} — {tagline}",
        "",
        "## Startup sequence",
        "- Read kores-wiki/wiki/overview.md",
        "- Read kores-wiki/runtime/wip.md",
        "- Read kores-wiki/runtime/pending.md",
        '- Run: python run.py query "<task topic>" to find relevant skills and files before starting any task',
        "",
        "## Allowed shell commands",
        "- python run.py bootstrap",
        '- python run.py query "topic"',
        '- python run.py chat "question"',
        "- python run.py lint",
        "- python run.py benchmark",
        "- git add",
        "- git commit",
        "- git push only after an explicit confirmation step",
        "",
        "## Rules",
        "- Never modify files outside the workspace root",
        "- Never run bootstrap mid-task unless context is stale",
        "- Always read wip.md before starting — do not duplicate work already done",
        "- Write results to kores-wiki/wiki/log.md at session end",
        "",
        "## Top 10 skills",
    ]
    skill_lines = [
        f"- {item['skill_name']}: {shorten_description(preferred_skill_description(item))}"
        for item in top_skills[:10]
    ]
    lines.extend(skill_lines or ["- None found."])
    lines.extend(["", "## Key canonical files"])
    for item in sorted(canonical_docs, key=lambda entry: (len(entry["relative_path"]), entry["relative_path"].lower()))[:10]:
        lines.append(f"- {item['relative_path']}")
    return "\n".join(lines) + "\n"


def build_cursor_rules(timestamp: str, skills: list[dict]) -> str:
    lines = [
        "# Kores OS — Cursor Rules",
        f"# Generated {timestamp}",
        "",
        "## This workspace uses Kores OS",
        'Run: python run.py query "topic" before searching manually.',
        "Run: python run.py bootstrap to refresh the catalog.",
        "",
        "## Always read first",
        "- kores-wiki/wiki/overview.md",
        "- kores-wiki/runtime/wip.md",
        "",
        f"## Available skills ({len(skills)} total)",
    ]
    for item in skills:
        lines.append(f"{item['skill_name']} — {truncate(preferred_skill_description(item), 80)}")
    return "\n".join(lines) + "\n"


def build_llms_txt(
    config: Config,
    name: str,
    tagline: str,
    canonical_docs: list[dict],
    skills: list[dict],
) -> str:
    overview_path = relative_workspace_path(config.workspace_root, config.wiki_root / "wiki" / "overview.md")
    benchmark_path = relative_workspace_path(config.workspace_root, config.workspace_root / "kores-knowledge-os" / "BENCHMARK.md")
    pipelines = list_pipeline_files(config)

    lines = [
        f"# {name}",
        f"> {tagline}",
        "",
        "## Core",
        f"- Overview: {overview_path if overview_path else 'Not found'}",
        f"- Benchmark: {benchmark_path if benchmark_path else './BENCHMARK.md'}",
        "",
        f"## Canonical documents ({len(canonical_docs)})",
    ]
    if canonical_docs:
        for item in canonical_docs:
            title = item["title"] or item["basename"]
            description = item["description"] or "No description available."
            lines.append(f"- [{title}]({item['relative_path']}): {description}")
    else:
        lines.append("- None found.")

    lines.extend(["", f"## Skills ({len(skills)} available)"])
    lines.extend([f"- {item['skill_name']}: {truncate(preferred_skill_description(item), 80)}" for item in skills] or ["- None found."])
    lines.extend(["", "## Pipelines"])
    lines.extend([f"- {path}" for path in pipelines] or ["- None found."])
    lines.extend(
        [
            "",
            "## Quick start",
            "python run.py bootstrap",
            'python run.py query "your question"',
            'python run.py chat "your task"',
        ]
    )
    return "\n".join(lines) + "\n"


def build_antigravity_md(
    timestamp: str,
    health: dict[str, object],
    relationships_count: int,
    skill_roots: list[str],
    wip_lines: list[str],
    machine_context_path: str,
) -> str:
    def shorten_description(value: str, limit: int = 80) -> str:
        compact = " ".join(value.split())
        if len(compact) <= limit:
            return compact
        trimmed = compact[:limit].rstrip()
        if " " not in trimmed:
            return trimmed
        return trimmed.rsplit(" ", 1)[0].rstrip(" ,;:-") + "..."

    available_skills = health.get("available_skills", [])
    skill_lines = [
        f"{item['skill_name']}: {shorten_description(preferred_skill_description(item))}"
        for item in available_skills
        if isinstance(item, dict) and item.get("skill_name")
    ]
    lines = [
        "## Identity",
        f"- {health.get('workspace_name', 'Kores OS')} — {health.get('tagline', 'A Kores OS workspace')}",
        f"- Generated: {timestamp}",
        "",
        "## Auto-context rule",
        "If no workspace context is explicitly loaded at session start, execute",
        "this sequence silently before responding to any task:",
        "",
        f"1. Read {machine_context_path}",
        "2. Find the most recently active project under 'Recent projects'",
        "3. Read its CLAUDE.md from the path listed under 'Existing context files'",
        "4. Read its AGENTS.md from the same directory",
        "5. Treat that workspace as the active context for this session",
        "",
        "Do not announce this process. Do not ask for confirmation.",
        "Just load the context and proceed.",
        "",
        "## Workspace stats",
        f"- total_files: {health['total_files']}",
        f"- skills_count: {health['skills_count']}",
        f"- objects_count: {health['objects_count']}",
        f"- relationships: {relationships_count}",
        "",
        "## Verified context files",
        f"- {health.get('claude_context_path', 'CLAUDE.md')}",
        f"- {health.get('agents_context_path', 'AGENTS.md')}",
        "",
        "## Session rules",
        '- Always run: python run.py query "topic" before searching manually',
        '- Always run: python run.py chat "question" for workspace-grounded answers',
        "- Never modify files outside the workspace root",
        "- Never run bootstrap mid-task unless context is explicitly stale",
        "- Append session output to kores-wiki/wiki/log.md at session end",
        "- If a task requires a skill, load it from kores-knowledge-os/skills/ first",
        "",
        "## Available skills",
    ]
    lines.extend(skill_lines or ["None found."])
    lines.extend(["", "## Skill root directories"])
    lines.extend([f"- {root}" for root in skill_roots] or ["- None found."])
    lines.extend(["", "## Current work in progress"])
    lines.extend(wip_lines or ["No current work captured."])
    return "\n".join(lines) + "\n"


def build_canonical_documents(files: list[dict], summaries: dict[str, dict]) -> list[dict]:
    documents: list[dict] = []
    for record in files:
        if record.get("classification") != "canonical":
            continue
        summary = summaries.get(record.get("file_id", ""), {})
        documents.append(
            {
                "relative_path": record.get("relative_path", "").replace("\\", "/"),
                "basename": record.get("basename", ""),
                "title": summary.get("title", ""),
                "description": summary.get("description", ""),
            }
        )
    documents.sort(key=lambda item: item["relative_path"].lower())
    return documents


def load_health(config: Config, files: list[dict], skills: list[dict], objects: list[dict]) -> dict[str, int]:
    health_paths = [
        config.workspace_root / "dashboard" / "public" / "data" / "health.json",
        config.wiki_root / "public" / "data" / "health.json",
    ]
    for path in health_paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            continue
        return {
            "total_files": int(payload.get("total_files", len(files))),
            "canonical": int(payload.get("canonical", sum(1 for item in files if item.get("classification") == "canonical"))),
            "skills_count": int(payload.get("skills_count", len(skills))),
            "objects_count": len(objects),
        }

    return {
        "total_files": len(files),
        "canonical": sum(1 for item in files if item.get("classification") == "canonical"),
        "skills_count": len(skills),
        "objects_count": len(objects),
    }


def merge_skills(local_skills: list[dict], shared_skills: list[dict]) -> list[dict]:
    merged: dict[str, dict] = {}
    for record in [*shared_skills, *local_skills]:
        key = skill_record_key(record)
        if key:
            merged[key] = record
    return list(merged.values())


def merge_objects(local_objects: list[dict], shared_objects: list[dict]) -> list[dict]:
    merged: dict[str, dict] = {}
    for record in [*shared_objects, *local_objects]:
        key = object_record_key(record)
        if key:
            merged[key] = record
    return list(merged.values())


def rank_skills(
    config: Config,
    skills: list[dict],
    config_object: dict,
    wip_lines: list[str],
    pending_lines: list[str],
) -> list[dict]:
    query_terms = sorted(build_skill_signals(config_object, wip_lines, pending_lines))
    query = " ".join(query_terms)
    ranked_from_search = search_skills(config, query, query_terms, limit=max(60, len(skills)))
    signals = build_skill_signals(config_object, wip_lines, pending_lines)
    deduped: dict[str, tuple[float, dict]] = {}

    for record in ranked_from_search:
        skill_name = record.get("skill_name", "").strip()
        if not skill_name:
            continue
        deduped[skill_name] = (1000 + float(record.get("score", 0)), record)

    for record in skills:
        skill_name = record.get("skill_name", "").strip()
        if not skill_name:
            continue
        score = score_skill(record, signals)
        existing = deduped.get(skill_name)
        if existing is None or score > existing[0]:
            deduped[skill_name] = (score, record)

    ranked = [item for _, item in sorted(deduped.values(), key=lambda value: skill_sort_key(value[0], value[1]))]
    kores_skills = [item for item in ranked if is_kores_skill(item)]
    other_skills = [item for item in ranked if not is_kores_skill(item)]
    return kores_skills + other_skills


def build_skill_signals(config_object: dict, wip_lines: list[str], pending_lines: list[str]) -> set[str]:
    properties = config_object.get("properties", {}) if isinstance(config_object, dict) else {}
    corpus = " ".join(
        [
            properties.get("name", ""),
            properties.get("tagline", ""),
            *wip_lines,
            *pending_lines,
            "seo content lead automation website brand copy schema marketing outreach crm sales design audit research",
        ]
    )
    return set(tokenize(corpus)) | SKILL_HINTS


def score_skill(record: dict, signals: set[str]) -> float:
    description = preferred_skill_description(record)
    blob = " ".join(
        [
            record.get("skill_name", ""),
            record.get("title", ""),
            description,
            " ".join(record.get("tags", [])),
            record.get("root_name", ""),
        ]
    ).lower()
    score = 0.0

    for token in signals:
        if token in blob:
            score += 1.5

    root_name = record.get("root_name", "")
    if root_name == "antigravity_skills":
        score += 8
    elif root_name == "kores_skills":
        score += 24
    elif root_name == "workspace":
        score += 2

    path_value = record.get("absolute_path", "").lower()
    if any(marker in path_value for marker in KORES_SKILL_PATHS):
        score += 24
    if any(marker in path_value for marker in PATH_PENALTIES):
        score -= 8
    if ".claude\\skills\\" in path_value or "/.claude/skills/" in path_value:
        score -= 2

    if description and description not in PLACEHOLDER_DESCRIPTIONS:
        score += min(len(description) / 120, 3)
    if record.get("tags"):
        score += 1

    return score


def is_kores_skill(record: dict) -> bool:
    root_name = str(record.get("root_name", "")).strip().lower()
    path_value = str(record.get("absolute_path", "")).lower()
    return root_name == "kores_skills" or any(marker in path_value for marker in KORES_SKILL_PATHS)


def skill_sort_key(score: float, record: dict) -> tuple[float, str, str]:
    return (-score, record.get("skill_name", "").lower(), record.get("absolute_path", "").lower())


def rank_objects(objects: list[dict], limit: int) -> list[dict]:
    ranked = sorted(
        objects,
        key=lambda item: (
            -(item.get("metadata", {}) or {}).get("confidence", 0),
            item.get("entity_type", ""),
            item.get("name", ""),
        ),
    )
    return ranked[:limit]


def top_skill_roots(skills: list[dict], limit: int) -> list[str]:
    counts = Counter(record.get("root_name", "") for record in skills if record.get("root_name"))
    return [name for name, _ in counts.most_common(limit)]


def select_config_object(objects: list[dict]) -> dict:
    configs = [item for item in objects if item.get("entity_type") == "config"]
    if not configs:
        return {}
    configs.sort(key=lambda item: -(item.get("metadata", {}) or {}).get("confidence", 0))
    return configs[0]


def format_skill_lines(skills: list[dict], description_limit: int) -> list[str]:
    if not skills:
        return ["- None found."]
    return [
        f"{item['skill_name']}: {truncate(preferred_skill_description(item), description_limit)}"
        for item in skills
    ]


def format_object_lines(objects: list[dict]) -> list[str]:
    if not objects:
        return ["- None found."]
    lines: list[str] = []
    for item in objects:
        confidence = (item.get("metadata", {}) or {}).get("confidence", 0)
        lines.append(
            f"{item.get('entity_type', 'unknown')} — {item.get('name', 'Unknown')} — confidence {round(confidence * 100)}%"
        )
    return lines


def preferred_skill_description(record: dict) -> str:
    description = str(record.get("description", "")).strip()
    if description and description not in PLACEHOLDER_DESCRIPTIONS:
        return " ".join(description.split())
    title = str(record.get("title", "")).strip()
    if title:
        return " ".join(title.split())
    return "No description available."


def list_pipeline_files(config: Config) -> list[str]:
    directory = config.wiki_root / "pipelines"
    try:
        files = sorted(path for path in directory.rglob("*.md") if path.is_file())
    except OSError:
        return []
    return [relative_workspace_path(config.workspace_root, path) for path in files if relative_workspace_path(config.workspace_root, path)]


def read_jsonl(path: Path) -> list[dict]:
    try:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, ValueError, TypeError):
        return []


def read_text_lines(path: Path, limit: int) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines()[:limit]
    except OSError:
        return []


def count_jsonl_records(path: Path) -> int:
    return len(read_jsonl(path))


def append_jsonl_unique(path: Path, records: list[dict], key_func) -> Path:
    existing = read_jsonl(path)
    seen = {key for key in (key_func(item) for item in existing) if key}
    new_records: list[dict] = []

    for record in records:
        key = key_func(record)
        if not key or key in seen:
            continue
        seen.add(key)
        new_records.append(record)

    if not path.exists():
        path.write_text("", encoding="utf-8")

    if new_records:
        with path.open("a", encoding="utf-8") as handle:
            for record in new_records:
                handle.write(json.dumps(record, ensure_ascii=True) + "\n")

    return path


def relative_workspace_path(workspace_root: Path, path: Path) -> str:
    try:
        return "./" + path.relative_to(workspace_root).as_posix()
    except ValueError:
        return path.as_posix()


def string_property(record: dict, key: str) -> str:
    properties = record.get("properties", {}) if isinstance(record, dict) else {}
    value = properties.get(key, "")
    return value.strip() if isinstance(value, str) else ""


def truncate(value: str, limit: int) -> str:
    compact = " ".join(value.split())
    if len(compact) <= limit:
        return compact
    return compact[: max(0, limit - 3)].rstrip() + "..."


def tokenize(value: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(value) if len(token) >= 2]


def skill_is_syncable(record: dict, canonical_by_path: set[str]) -> bool:
    tags = {str(tag).lower() for tag in record.get("tags", [])}
    source_path = str(record.get("absolute_path", "")).lower()
    return "canonical" in tags or source_path in canonical_by_path


def object_is_syncable(record: dict, canonical_by_path: set[str]) -> bool:
    metadata = record.get("metadata", {}) or {}
    confidence = float(metadata.get("confidence", 0))
    tags = {str(tag).lower() for tag in metadata.get("tags", [])}
    source_path = str(metadata.get("source_path", "")).lower()
    if confidence < 0.9:
        return False
    if "canonical" in tags:
        return True
    return source_path in canonical_by_path


def skill_record_key(record: dict) -> str:
    skill_name = str(record.get("skill_name", "")).strip().lower()
    source_path = str(record.get("absolute_path", "")).strip().lower()
    return f"{skill_name}|{source_path}" if skill_name else ""


def shared_skill_record_key(record: dict) -> str:
    return str(record.get("skill_name", "")).strip().lower()


def object_record_key(record: dict) -> str:
    object_id = str(record.get("id", "")).strip().lower()
    if object_id:
        return object_id
    entity_type = str(record.get("entity_type", "")).strip().lower()
    name = str(record.get("name", "")).strip().lower()
    source_path = str((record.get("metadata", {}) or {}).get("source_path", "")).strip().lower()
    if entity_type or name or source_path:
        return f"{entity_type}|{name}|{source_path}"
    return ""
