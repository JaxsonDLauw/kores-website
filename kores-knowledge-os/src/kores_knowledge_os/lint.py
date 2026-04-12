from __future__ import annotations

from datetime import datetime, UTC, timedelta
from pathlib import Path
import json
import re

from .config import Config


MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
WIKI_LINK_RE = re.compile(r"\[\[([^\]|#]+)")
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"Bearer\s+[A-Za-z0-9_\-]{24,}"),
]


def run_lint(config: Config) -> dict:
    files = [json.loads(line) for line in (config.catalog_root / "files.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    canonical_markdown = [item for item in files if item["classification"] == "canonical" and item["extension"] == ".md"]

    issues: list[str] = []
    issues.extend(check_missing_index_entries(config))
    issues.extend(check_wip_stale(config))
    issues.extend(check_pending_dates(config))
    issues.extend(check_broken_markdown_paths(canonical_markdown))
    issues.extend(check_orphan_canonical_files(canonical_markdown))
    issues.extend(check_secrets(canonical_markdown))
    issues.extend(check_orphaned_objects(config))
    issues.extend(check_broken_object_relations(config))

    lint_path = config.runtime_root / "lint.md"
    lines = ["# Lint", "", f"- Generated at: `{datetime.now(UTC).isoformat()}`", f"- Issue count: `{len(issues)}`", "", "## Issues"]
    if issues:
        lines.extend(f"- {issue}" for issue in issues)
    else:
        lines.append("- None")
    lint_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"lint_warnings": len(issues), "lint_path": str(lint_path)}


def check_missing_index_entries(config: Config) -> list[str]:
    index_path = config.wiki_root / "wiki" / "index.md"
    if not index_path.exists():
        return ["`kores-wiki/wiki/index.md` is missing."]
    index_content = index_path.read_text(encoding="utf-8", errors="ignore")
    issues: list[str] = []
    for path in sorted((config.wiki_root / "wiki").rglob("*.md")):
        if path.name in {"index.md", "log.md"}:
            continue
        relative = path.relative_to(config.wiki_root / "wiki").as_posix()
        if relative not in index_content and path.name not in index_content:
            issues.append(f"Wiki page missing from index: `{relative}`")
    return issues


def check_wip_stale(config: Config) -> list[str]:
    wip_path = config.runtime_root / "wip.md"
    if not wip_path.exists():
        return ["`kores-wiki/runtime/wip.md` is missing."]
    age = datetime.now(UTC) - datetime.fromtimestamp(wip_path.stat().st_mtime, UTC)
    if age > timedelta(hours=48):
        return [f"`wip.md` is stale at {int(age.total_seconds() // 3600)} hours old."]
    return []


def check_pending_dates(config: Config) -> list[str]:
    pending_path = config.runtime_root / "pending.md"
    if not pending_path.exists():
        return ["`kores-wiki/runtime/pending.md` is missing."]
    content = pending_path.read_text(encoding="utf-8", errors="ignore")
    issues: list[str] = []
    for match in DATE_RE.finditer(content):
        try:
            parsed = datetime.fromisoformat(match.group(1)).replace(tzinfo=UTC)
        except ValueError:
            continue
        if datetime.now(UTC) - parsed > timedelta(days=14):
            issues.append(f"`pending.md` contains an item older than 14 days: `{match.group(1)}`")
    return issues


def check_broken_markdown_paths(canonical_markdown: list[dict]) -> list[str]:
    issues: list[str] = []
    for record in canonical_markdown:
        path = Path(record["absolute_path"])
        content = path.read_text(encoding="utf-8", errors="ignore")
        for match in MARKDOWN_LINK_RE.finditer(content):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                issues.append(f"Broken markdown path in `{path}` -> `{target}`")
        for match in WIKI_LINK_RE.finditer(content):
            target = match.group(1).strip()
            if not target:
                continue
            resolved = path.parent / f"{target}.md"
            wiki_resolved = path.parents[2] / "wiki" / f"{target}.md" if len(path.parents) >= 3 else resolved
            if not resolved.exists() and not wiki_resolved.exists():
                issues.append(f"Broken wiki link in `{path}` -> `[[{target}]]`")
    return issues


def check_orphan_canonical_files(canonical_markdown: list[dict]) -> list[str]:
    canonical_paths = {Path(item["absolute_path"]).resolve() for item in canonical_markdown}
    inbound_counts = {path: 0 for path in canonical_paths}

    for record in canonical_markdown:
        path = Path(record["absolute_path"]).resolve()
        content = path.read_text(encoding="utf-8", errors="ignore")
        for match in MARKDOWN_LINK_RE.finditer(content):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            resolved = (path.parent / target).resolve()
            if resolved in inbound_counts and resolved != path:
                inbound_counts[resolved] += 1
        for match in WIKI_LINK_RE.finditer(content):
            target = match.group(1).strip()
            if not target:
                continue
            possible = (path.parent / f"{target}.md").resolve()
            if possible in inbound_counts and possible != path:
                inbound_counts[possible] += 1

    issues: list[str] = []
    for path, count in sorted(inbound_counts.items(), key=lambda item: str(item[0]).lower()):
        if count == 0:
            issues.append(f"Canonical markdown file has zero inbound links: `{path}`")
    return issues


def check_secrets(canonical_markdown: list[dict]) -> list[str]:
    issues: list[str] = []
    for record in canonical_markdown:
        path = Path(record["absolute_path"])
        content = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in SECRET_PATTERNS:
            if pattern.search(content):
                issues.append(f"Potential secret pattern found in `{path}`")
                break
    return issues


def check_orphaned_objects(config: Config) -> list[str]:
    objects_path = config.catalog_root / "objects.jsonl"
    files_path = config.catalog_root / "files.jsonl"
    if not objects_path.exists() or not files_path.exists():
        return []

    objects = [json.loads(line) for line in objects_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    canonical_markdown = [
        json.loads(line)
        for line in files_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    canonical_markdown = [
        item for item in canonical_markdown
        if item["classification"] == "canonical" and item["extension"] == ".md"
    ]

    content_by_path: dict[Path, str] = {}
    for record in canonical_markdown:
        path = Path(record["absolute_path"]).resolve()
        content_by_path[path] = path.read_text(encoding="utf-8", errors="ignore").lower()

    issues: list[str] = []
    for item in objects:
        object_id = item.get("id", "").strip()
        object_name = item.get("name", "").strip()
        source_path_raw = item.get("metadata", {}).get("source_path", "")
        source_path = Path(source_path_raw).resolve() if source_path_raw else None

        has_inbound_reference = False
        for path, content in content_by_path.items():
            if source_path is not None and path == source_path:
                continue
            if object_id and object_id.lower() in content:
                has_inbound_reference = True
                break
            if object_name and object_name.lower() in content:
                has_inbound_reference = True
                break

        if not has_inbound_reference:
            issues.append(
                f"Object has no inbound references: `{object_id}` ({item.get('entity_type', '')}: {object_name})"
            )

    return issues


def check_broken_object_relations(config: Config) -> list[str]:
    objects_path = config.catalog_root / "objects.jsonl"
    if not objects_path.exists():
        return []

    objects = [json.loads(line) for line in objects_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    valid_ids = {item.get("id", "") for item in objects if item.get("id")}

    issues: list[str] = []
    for item in objects:
        object_id = item.get("id", "")
        relations = item.get("relations", {})
        for key in ("parent", "children", "related"):
            targets = relations.get(key, [])
            if isinstance(targets, str):
                targets = [targets]
            for target_id in targets:
                if target_id and target_id not in valid_ids:
                    issues.append(
                        f"Broken object relation in `{object_id}`: references missing object `{target_id}`"
                    )
    return issues
