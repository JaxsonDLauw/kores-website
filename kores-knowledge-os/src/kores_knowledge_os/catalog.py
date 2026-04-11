from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime, UTC
from hashlib import sha1
from pathlib import Path
import json
import mimetypes
import os

from .config import Config, ScanRoot


TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".html",
    ".htm",
    ".css",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".json",
    ".jsonl",
    ".xml",
    ".yaml",
    ".yml",
    ".toml",
    ".py",
    ".sh",
    ".ps1",
    ".sql",
    ".csv",
}


@dataclass(slots=True)
class FileRecord:
    file_id: str
    root_name: str
    absolute_path: str
    relative_path: str
    extension: str
    kind: str
    classification: str
    size_bytes: int
    modified_at: str
    depth: int
    basename: str
    tags: list[str]


def build_catalog(config: Config) -> dict:
    config.catalog_root.mkdir(parents=True, exist_ok=True)

    files_path = config.catalog_root / "files.jsonl"
    folders_path = config.catalog_root / "folders.json"
    stats_path = config.catalog_root / "stats.json"
    roots_path = config.catalog_root / "roots.json"
    summary_path = config.catalog_root / "summary.md"

    folder_counts: dict[str, Counter] = defaultdict(Counter)
    extension_counts: Counter[str] = Counter()
    classification_counts: Counter[str] = Counter()
    root_counts: Counter[str] = Counter()

    total_files = 0
    generated_at = datetime.now(UTC).isoformat()

    with files_path.open("w", encoding="utf-8", newline="\n") as handle:
        for root in config.roots:
            if not root.path.exists():
                continue
            for path in iter_files(root, config):
                stat = path.stat()
                relative_path = str(path.relative_to(root.path))
                extension = path.suffix.lower()
                classification = classify_path(config, root, path)
                kind = infer_kind(path, extension)
                tags = infer_tags(path, relative_path, classification)

                record = FileRecord(
                    file_id=sha1(str(path).encode("utf-8")).hexdigest()[:12],
                    root_name=root.name,
                    absolute_path=str(path),
                    relative_path=relative_path,
                    extension=extension,
                    kind=kind,
                    classification=classification,
                    size_bytes=stat.st_size,
                    modified_at=datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(),
                    depth=len(path.relative_to(root.path).parts),
                    basename=path.name,
                    tags=tags,
                )
                handle.write(json.dumps(asdict(record), ensure_ascii=True) + "\n")

                total_files += 1
                root_counts[root.name] += 1
                extension_counts[extension or "<none>"] += 1
                classification_counts[classification] += 1
                parent_key = f"{root.name}:{path.parent}"
                folder_counts[parent_key]["files"] += 1
                folder_counts[parent_key]["bytes"] += stat.st_size

    folder_records = []
    for key, counts in sorted(folder_counts.items()):
        root_name, folder_path = key.split(":", 1)
        folder_records.append(
            {
                "root_name": root_name,
                "folder_path": folder_path,
                "files": counts["files"],
                "bytes": counts["bytes"],
            }
        )

    stats = {
        "generated_at": generated_at,
        "total_files": total_files,
        "classification_counts": dict(classification_counts),
        "root_counts": dict(root_counts),
        "top_extensions": extension_counts.most_common(20),
        "roots": [
            {
                "name": root.name,
                "path": str(root.path),
                "default_classification": root.default_classification,
            }
            for root in config.roots
            if root.path.exists()
        ],
    }

    folders_path.write_text(json.dumps(folder_records, indent=2) + "\n", encoding="utf-8")
    stats_path.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    roots_path.write_text(json.dumps(stats["roots"], indent=2) + "\n", encoding="utf-8")
    summary_path.write_text(build_summary(stats), encoding="utf-8")

    return stats


def iter_files(root: ScanRoot, config: Config):
    for current_root, dirs, files in os.walk(root.path):
        current_root_lower = str(current_root).lower()
        filtered_dirs = []
        for name in dirs:
            name_lower = name.lower()
            candidate_path = f"{current_root_lower}\\{name_lower}"
            if name_lower in config.ignore_dir_names:
                continue
            if any(fragment in candidate_path for fragment in config.ignore_dir_names if "\\" in fragment or "/" in fragment):
                continue
            filtered_dirs.append(name)
        dirs[:] = filtered_dirs
        for filename in files:
            path = Path(current_root) / filename
            if path.suffix.lower() in config.ignore_extensions:
                continue
            yield path


def classify_path(config: Config, root: ScanRoot, path: Path) -> str:
    haystack = str(path).lower()
    for fragment in config.canonical_path_fragments:
        if fragment in haystack:
            return "canonical"
    for fragment in config.volatile_path_fragments:
        if fragment in haystack:
            return "volatile_exhaust"
    for fragment in config.working_memory_path_fragments:
        if fragment in haystack:
            return "working_memory"
    return root.default_classification


def infer_kind(path: Path, extension: str) -> str:
    if extension in TEXT_EXTENSIONS:
        return "text"
    mime_type, _ = mimetypes.guess_type(path.name)
    if mime_type:
        if mime_type.startswith("image/"):
            return "image"
        if mime_type.startswith("video/"):
            return "video"
        if mime_type.startswith("audio/"):
            return "audio"
        if mime_type.startswith("text/"):
            return "text"
    return "binary"


def infer_tags(path: Path, relative_path: str, classification: str) -> list[str]:
    tags = [classification]
    lower = f"{path} {relative_path}".lower()
    if "kores" in lower:
        tags.append("kores")
    if path.name == "AGENTS.md":
        tags.append("instructions")
    if path.name == "SKILL.md":
        tags.append("skill")
    if path.name.lower() == "readme.md":
        tags.append("readme")
    if "wiki" in lower:
        tags.append("wiki")
    return sorted(set(tags))


def build_summary(stats: dict) -> str:
    lines = [
        "# Catalog Summary",
        "",
        f"- Generated at: `{stats['generated_at']}`",
        f"- Total files indexed: `{stats['total_files']}`",
        f"- Canonical: `{stats['classification_counts'].get('canonical', 0)}`",
        f"- Working memory: `{stats['classification_counts'].get('working_memory', 0)}`",
        f"- Volatile exhaust: `{stats['classification_counts'].get('volatile_exhaust', 0)}`",
        "",
        "## Roots",
    ]
    for root in stats["roots"]:
        lines.append(f"- `{root['name']}` -> `{root['path']}`")

    lines.extend(["", "## Top Extensions"])
    for extension, count in stats["top_extensions"]:
        lines.append(f"- `{extension}`: `{count}`")

    return "\n".join(lines) + "\n"
